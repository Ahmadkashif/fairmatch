"""The simulated queue on February 2013, with the curve fitted on January."""
from study import month
from fairmatch.curve import fit
from fairmatch.queue import arrivals, by_rule
from fairmatch.report import WIDTHS

curve = fit(month("2013-01"))
games = [g for g in month("2013-02") if g[1] != "correspondence"]
pools = {}
for g in games:
    pools.setdefault(g[1], []).append(g)
for blur in (600, 1800):
    queues = [arrivals(p, blur) for p in pools.values()]
    for w, grow in [(w, 0) for w in WIDTHS] + [(50, 1), (50, 3)]:
        print(f"moved by up to {blur} s, gap {w}, growing {grow}:", {k: round(v, 3) for k, v in by_rule(queues, curve, w, 300, 0.75, grow).items()})
print("real one-sided share", round(sum(abs(g[2] - g[3]) >= curve.gap_for(0.75) for g in games) / len(games), 3), "of", len(games))
