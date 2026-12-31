"""Read a match log. A match is (time in seconds or None, pool, rating of A, rating of B, points for A)."""
import csv
import re
import sys
from datetime import datetime, timezone

POINTS = {"1": 1.0, "1.0": 1.0, "0": 0.0, "0.0": 0.0, "0.5": 0.5, "a": 1.0, "b": 0.0, "draw": 0.5}
RESULT = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}
FIELDS = ["time", "pool", "rating_a", "rating_b", "result"]


class BadLog(Exception):
    pass


def when(text):
    text = (text or "").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        t = datetime.fromisoformat(text)
        return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def read_csv(path):
    """Returns the matches and how many rows were skipped."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = csv.DictReader(f)
            missing = [c for c in FIELDS[2:] if c not in (rows.fieldnames or [])]
            if missing:
                raise BadLog(f"{path} needs a column called {' and '.join(missing)}")
            out, bad = [], 0
            for r in rows:
                try:
                    a, b = float(r["rating_a"]), float(r["rating_b"])
                    if not (abs(a) < 1e6 and abs(b) < 1e6):
                        raise ValueError
                    out.append((when(r.get("time")), r.get("pool") or "all", a, b, POINTS[r["result"].strip().lower()]))
                except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
                    bad += 1
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise BadLog(f"cannot read {path}: {e}") from None
    if not out:
        raise BadLog(f"{path} has no usable matches")
    return out, bad


def read_pgn(lines):
    """Rated games from a Lichess file, one at a time. Player names are never kept."""
    tag = re.compile(r'^\[(Event|Result|UTCDate|UTCTime|WhiteElo|BlackElo) "([^"]*)"\]')
    game = {}
    for line in lines:
        if line.startswith("["):
            m = tag.match(line)
            if m:
                game[m[1]] = m[2]
        elif game and line.strip():
            try:
                t = datetime.strptime(game["UTCDate"] + game["UTCTime"], "%Y.%m.%d%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
                pool = re.match(r"Rated (\w+)", game["Event"])
                yield t, pool[1].lower(), float(game["WhiteElo"]), float(game["BlackElo"]), RESULT[game["Result"]]
            except (KeyError, ValueError, TypeError):
                pass
            game = {}


def convert(lines, out):
    w = csv.writer(out, lineterminator="\n")
    w.writerow(FIELDS)
    n = 0
    for t, pool, a, b, p in read_pgn(lines):
        w.writerow([int(t), pool, int(a), int(b), f"{p:g}"])
        n += 1
    print(f"{n} games written. Player names were left out.", file=sys.stderr)
    return n
