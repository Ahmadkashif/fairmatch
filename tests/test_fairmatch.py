import csv
import json
import math
import random
import re

import pytest

from fairmatch import cli
from fairmatch.curve import PLAIN, Curve, bands, fit
from fairmatch.log import BadLog, read_csv, read_pgn
from fairmatch.queue import arrivals, by_rule, simulate
from fairmatch.report import build


def made(n, curve, seed=1, start=0.0, draws=0.0):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        a, b = rng.gauss(1500, 200), rng.gauss(1500, 200)
        p = 0.5 if rng.random() < draws else float(rng.random() < curve.points(a - b))
        out.append((start + i * 30.0, "all", a, b, p))
    return out


def test_plain_curve_is_the_elo_formula():
    assert PLAIN.points(200) == pytest.approx(1 / (1 + 10 ** (-200 / 400)))
    assert PLAIN.gap_for(0.75) == pytest.approx(190.85, abs=0.01)
    assert PLAIN.points(PLAIN.gap_for(0.9)) == pytest.approx(0.9)
    assert PLAIN.points(1e6) == 1 and PLAIN.points(-1e6) == pytest.approx(0)


def test_fit_finds_a_known_curve():
    true = Curve(0.004, 0.2)
    c = fit(made(40000, true))
    assert c.slope == pytest.approx(0.004, rel=0.05) and c.side == pytest.approx(0.2, abs=0.04)


def test_swapping_the_sides_only_turns_the_head_start_around():
    m = made(3000, Curve(0.005, 0.3))
    a, b = fit(m), fit([(t, q, y, x, 1 - p) for t, q, x, y, p in m])
    assert a.slope == pytest.approx(b.slope) and a.side == pytest.approx(-b.side)


def test_one_sided_logs_do_not_break_the_fit():
    m = [(None, "all", 1600.0, 1500.0, 1.0)] * 300      # the favourite always wins
    c = fit(m)
    assert math.isfinite(c.slope) and c.points(100) > 0.99


def test_bands_look_from_the_higher_side():
    m = [(None, "all", 1500.0, 1700.0, 0.0), (None, "all", 1700.0, 1500.0, 1.0), (None, "all", 1700.0, 1500.0, 0.5)]
    row, = bands(m, PLAIN)
    assert row["matches"] == 3 and row["real"] == pytest.approx(2.5 / 3) and row["elo"] == pytest.approx(PLAIN.points(200))


def test_queue_by_hand():
    players = [(0, 1500), (10, 1800), (20, 1520), (400, 1500)]
    gaps, waits, left = simulate(players, 50, 300)
    assert gaps == [20] and sorted(waits) == [0, 20] and left == 2
    gaps, waits, left = simulate(players, 400, 300)
    assert gaps == [300] and sorted(waits) == [0, 10] and left == 2     # the first pair takes both, the others come too far apart


def test_closest_waiting_player_is_taken():
    assert simulate([(0, 1500), (1, 1700), (2, 1690)], 100, 60)[0] == [10]


def test_a_growing_gap_pairs_later():
    gaps, waits, left = simulate([(0, 1500), (0, 1600)], 50, 300, grow=1)
    assert gaps == [100] and waits == [50, 50] and left == 0
    assert simulate([(0, 1500), (0, 1600)], 50, 49, grow=1)[2] == 2     # both gave up one second too soon


def test_every_player_is_counted_once_and_no_gap_is_too_wide():
    players = arrivals(made(2000, PLAIN))
    for width in (30, 150, math.inf):
        gaps, waits, left = simulate(players, width, 120)
        assert 2 * len(gaps) == len(waits) and len(waits) + left == len(players)
        assert max(gaps) <= width and min(waits) >= 0 and max(waits) <= 120


def test_wider_search_means_shorter_waits_and_more_one_sided_matches():
    p = [arrivals(made(3000, PLAIN))]
    rows = [by_rule(p, PLAIN, w, 300, 0.75) for w in (50, 200, 400, math.inf)]
    assert [r["wait"] for r in rows] == sorted((r["wait"] for r in rows), reverse=True)
    assert [r["one_sided"] for r in rows] == sorted(r["one_sided"] for r in rows)


def test_pools_are_not_mixed():
    a = [(0.0, "fast", 1500.0, 1500.0, 1.0)]
    b = [(0.0, "slow", 1500.0, 1500.0, 1.0)]
    r = by_rule([arrivals(a, blur=0)[:1], arrivals(b, blur=0)[:1]], PLAIN, 100, 60, 0.75)
    assert r["matches"] == 0 and r["left"] == 1


PGN = """[Event "Rated Blitz game"]
[White "SECRETNAME"]
[Black "OTHERNAME"]
[Result "1/2-1/2"]
[UTCDate "2013.01.31"]
[UTCTime "10:00:00"]
[WhiteElo "1500"]
[BlackElo "1600"]

1. e4 e5 1/2-1/2

[Event "Rated Blitz game"]
[Result "*"]
[UTCDate "2013.01.31"]
[UTCTime "10:00:00"]
[WhiteElo "1500"]
[BlackElo "?"]

*
"""


def test_convert_drops_names_and_unfinished_games(tmp_path, capsys):
    assert list(read_pgn(PGN.splitlines(True))) == [(1359626400.0, "blitz", 1500.0, 1600.0, 0.5)]
    f = tmp_path / "g.pgn"
    f.write_text(PGN)
    assert cli.main(["convert", str(f)]) == 0
    out = capsys.readouterr().out
    assert "NAME" not in out and "1359626400,blitz,1500,1600,0.5" in out


def save(path, matches, times=True):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "pool", "rating_a", "rating_b", "result"])
        w.writerows([t if times else "", q, a, b, p] for t, q, a, b, p in matches)
    return str(path)


def test_report_command(tmp_path, capsys):
    f = save(tmp_path / "m.csv", made(2000, Curve(0.004)))
    with open(f, "a") as h:
        h.write("0,all,x,1500,1\n0,all,1500,1500,7\n0,all,nan,1500,1\n")
    assert cli.main(["report", f, "--widths", "50,any", "--json"]) == 0
    got = capsys.readouterr()
    r = json.loads(got.out)
    assert "3 rows skipped" in got.err and r["matches"] == 2000 and [q["width"] for q in r["queue"]] == [50, None]
    assert r["limit_low"] < r["limit"] < r["limit_high"]
    assert cli.main(["report", save(tmp_path / "n.csv", made(500, PLAIN), times=False), "--page", str(tmp_path / "p.html")]) == 0
    assert "no queue was simulated" in capsys.readouterr().out and "simulated" not in (tmp_path / "p.html").read_text()


def test_times_in_iso_form(tmp_path):
    f = tmp_path / "m.csv"
    f.write_text("time,rating_a,rating_b,result\n2013-01-31T10:00:00Z,1500,1600,A\n2013-01-31 12:00:00+02:00,1500,1600,draw\n")
    assert read_csv(f) == ([(1359626400.0, "all", 1500.0, 1600.0, 1.0), (1359626400.0, "all", 1500.0, 1600.0, 0.5)], 0)


def test_ratings_that_mean_nothing_are_refused():
    with pytest.raises(BadLog, match="do not predict"):
        build(made(1000, Curve(0.0)))
    with pytest.raises(BadLog, match="do not predict"):
        build(made(1000, Curve(-0.005)))
    with pytest.raises(BadLog, match="do not predict"):
        build([(None, "all", 1500.0, 1500.0, float(i % 2)) for i in range(200)])
    with pytest.raises(BadLog, match="only 50"):
        build(made(50, PLAIN))


@pytest.mark.parametrize("body", ["", "rating_a,rating_b\n1,2\n", "rating_a,rating_b,result\n"])
def test_bad_files_give_a_message_and_code_2(tmp_path, capsys, body):
    f = tmp_path / "bad.csv"
    f.write_text(body)
    assert cli.main(["report", str(f)]) == 2 and cli.main(["report", str(tmp_path / "none.csv")]) == 2
    assert capsys.readouterr().err.count("fairmatch:") == 2


def test_demo_page_is_self_contained(tmp_path, capsys):
    out = tmp_path / "index.html"
    assert cli.main(["demo", "--out", str(out)]) == 0
    text, html = capsys.readouterr().out, out.read_text()
    ours, elo = map(float, re.search(r"fitted ([\d.]+) points, Elo ([\d.]+)", text).groups())
    assert ours < elo
    assert not re.search(r"<script src|<link|<img|url\(|https?://", html) and "waits are simulated" in html
