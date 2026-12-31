"""study.py dev: choose on January. study.py test: score February with the January fit, once."""
import json, math, pathlib, random, subprocess, sys
from collections import defaultdict
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / "src"))
from fairmatch.curve import PLAIN, Curve, bands, fit, group, loss  # noqa: E402
from fairmatch.log import read_pgn  # noqa: E402

def month(m):
    p = subprocess.Popen(["zstd", "-dc", str(R / f"data/lichess_{m}.pgn.zst")], stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    return list(read_pgn(p.stdout))

class Table:
    """The simple rival: the real share in January for each 25-point step."""
    def __init__(self, games):
        self.c = defaultdict(lambda: [1.0, 0.5])
        for _, _, a, b, p in games: x = self.c[self.key(a - b)]; x[0] += 1; x[1] += p
        self.c = dict(self.c)
    key = staticmethod(lambda g: max(-32, min(31, math.floor(g / 25))))
    def points(self, g): n, p = self.c.get(self.key(g), (2, 1)); return p / n

def off(rows, k): return sum(r["matches"] * abs(r["real"] - r[k]) for r in rows) / sum(r["matches"] for r in rows)

def compare(train, test):
    c = fit(train); cells = group(test); rows = bands(test, c); tr = bands(test, Table(train)); 
    print("curve", c, "elo-scale", c.slope * 400 / math.log(10)); 
    for r in rows: print({k: round(v, 4) for k, v in r.items()})
    out = {"train": len(train), "test": len(test), "curve": [c.slope, c.side],
           "log_loss": {n: round(loss(m, cells), 5) for n, m in (("fairmatch", c), ("table", Table(train)), ("elo", PLAIN), ("coin", Curve(0)))},
           "average_miss": {"fairmatch": round(off(rows, "fitted"), 4), "table": round(off(tr, "fitted"), 4), "elo": round(off(rows, "elo"), 4)},
           "gap_for_75": [round(c.gap_for(.75)), round(PLAIN.gap_for(.75))], "bands": [{k: (None if v == math.inf else round(v, 4)) for k, v in r.items()} for r in rows]}
    print({k: out[k] for k in ("log_loss", "average_miss", "gap_for_75")}); return c, out

if __name__ == "__main__":
    jan = month("2013-01"); print(len(jan))
    if sys.argv[1] == "dev":
        cut = 1359072000  # 25 January 2013
        a, b = [g for g in jan if g[0] < cut], [g for g in jan if g[0] >= cut]
        compare(a, b); cells = group(b)
        for n in (200, 500, 1000, 2000, 5000, 20000):
            ls = [loss(fit(random.Random(s).sample(a, n)), cells) for s in range(10)]; print(n, "loss", round(sum(ls) / 10, 5), "beats elo", sum(x < loss(PLAIN, cells) for x in ls), "of 10")
        from collections import Counter; print(Counter(g[1] for g in jan))
        for pool in ("blitz", "bullet", "classical"): c = fit([g for g in jan if g[1] == pool]); print(pool, c, c.gap_for(.75))
    else:
        feb = month("2013-02"); c, out = compare(jan, feb); days = defaultdict(list)
        for g in feb: days[int(g[0] // 86400)].append(g)
        per = [(len(v), loss(c, group(v)), loss(PLAIN, group(v))) for v in days.values()]; rng = random.Random(0); d = []
        for _ in range(2000): s = rng.choices(per, k=len(per)); d.append(sum(n * (e - o) for n, o, e in s) / sum(n for n, _, _ in s))
        d.sort(); out["elo_loss_minus_ours"] = [round(d[50], 5), round(d[1949], 5)]; print(out["elo_loss_minus_ours"])
        (R / "study/test.json").write_text(json.dumps(out, indent=1) + "\n")
