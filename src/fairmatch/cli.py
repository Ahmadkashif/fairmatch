"""Command line: report, convert, demo."""
import argparse
import json
import math
import sys
from dataclasses import asdict
from pathlib import Path

from . import page
from .log import BadLog, convert, read_csv
from .report import WIDTHS, build

EXAMPLE = Path(__file__).parent / "example" / "matches.csv"


def gap(x):
    return "any" if x == math.inf else f"{x:g}"


def clock(seconds):
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def show(r):
    s = f"{r['one_sided']:.0%}"
    print(f"{r['matches']} matches. A match is one-sided when the favourite is expected to take {s} of the points or more.")
    print(f"That happens from a rating gap of {r['limit']:.0f} ({r['limit_low']:.0f} to {r['limit_high']:.0f}). The standard Elo formula says {r['limit_elo']:.0f}.")
    print(f"{r['now']:.1%} of the matches in this log were one-sided.\n")
    print(f"Points the higher-rated side took, in the last {r['held_back']} matches (not used for this fit)")
    print("rating gap    matches   real  fitted    Elo")
    for b in r["bands"]:
        name = f"{b['from']}+" if b["to"] == math.inf else f"{b['from']} to {b['to']}"
        print(f"{name:<12}{b['matches']:>9}{b['real']:>7.1%}{b['fitted']:>8.1%}{b['elo']:>7.1%}")
    print(f"average miss: fitted {r['miss'] * 100:.1f} points, Elo {r['miss_elo'] * 100:.1f} points\n")
    if not r["queue"]:
        print("No times in this log, so no queue was simulated.")
        return
    more = f", growing {r['grow']:g} for each second of waiting" if r["grow"] else ""
    print(f"Simulated queue: players arrive as in the log and leave after {clock(r['patience'])}{more}")
    print("allowed gap   one-sided   favourite takes   average wait   left unmatched")
    for q in r["queue"]:
        print(f"{gap(q['width']):<12}{q['one_sided']:>11.1%}{q['favourite']:>18.1%}{clock(q['wait']):>15}{q['left']:>17.1%}")


def plain(x):
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    return None if x == math.inf else x


def cmd_report(a):
    matches, bad = read_csv(a.log)
    if a.pool:
        matches = [m for m in matches if m[1] == a.pool]
        if not matches:
            raise BadLog(f"no matches in a pool called {a.pool}")
    r = build(matches, a.one_sided, a.widths, a.patience, a.grow)
    if bad:
        print(f"{bad} rows skipped because a value was missing or not understood.", file=sys.stderr)
    if a.json:
        print(json.dumps(plain({**r, "curve": asdict(r["curve"])}), indent=1))
    else:
        show(r)
    if a.page:
        save(a.page, r, "")
    return 0


def save(path, r, source):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page.build(r, source), encoding="utf-8")
    print(f"Wrote {path}", file=sys.stderr)


def cmd_convert(a):
    if a.pgn == "-":
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        n = convert(sys.stdin, sys.stdout)
    else:
        with open(a.pgn, encoding="utf-8", errors="replace") as f:
            n = convert(f, sys.stdout)
    return 0 if n else 2


def cmd_demo(a):
    r = build(read_csv(EXAMPLE)[0])
    show(r)
    save(a.out, r, "Rated games played on Lichess from 29 to 31 January 2013, from the Lichess open database (CC0), without player names.")
    return 0


def number(low, high):
    def check(text):
        v = float(text)
        if not low <= v <= high:
            raise argparse.ArgumentTypeError(f"must be from {low:g} to {high:g}")
        return v
    return check


def width_list(text):
    out = sorted({math.inf if x.strip() == "any" else float(x) for x in text.split(",")})
    if not all(x >= 0 for x in out):
        raise argparse.ArgumentTypeError("gaps cannot be negative")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="fairmatch", description="Shows how one-sided matches get as a game widens its search for opponents.")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report", help="study a CSV with rating_a, rating_b, result and, if you have them, time and pool")
    r.add_argument("log")
    r.add_argument("--pool", help="use only this pool")
    r.add_argument("--one-sided", type=number(0.51, 0.99), default=0.75, help="points share of the favourite that counts as one-sided (0.75)")
    r.add_argument("--widths", type=width_list, default=WIDTHS, help="allowed rating gaps to try, such as 50,100,any")
    r.add_argument("--patience", type=number(1, 86400), default=300, help="seconds before a player leaves the queue (300)")
    r.add_argument("--grow", type=number(0, 1e6), default=0.0, help="rating points added to the allowed gap for each second of waiting (0)")
    r.add_argument("--json", action="store_true")
    r.add_argument("--page", help="also write a web page here")
    r.set_defaults(run=cmd_report)
    c = sub.add_parser("convert", help="turn a Lichess PGN file into a match log, without player names")
    c.add_argument("pgn", help="a file, or - for standard input")
    c.set_defaults(run=cmd_convert)
    d = sub.add_parser("demo", help="study three days of chess games and write a page")
    d.add_argument("--out", default="demo/index.html")
    d.set_defaults(run=cmd_demo)
    a = p.parse_args(argv)
    try:
        return a.run(a)
    except (BadLog, OSError) as e:
        print(f"fairmatch: {e}", file=sys.stderr)
        return 2
