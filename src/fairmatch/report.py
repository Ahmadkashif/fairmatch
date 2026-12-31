"""Everything the report says, from one match log."""
import math

from .curve import PLAIN, bands, fit
from .log import BadLog
from .queue import arrivals, by_rule

WIDTHS = (50, 100, 150, 200, 300, 400, math.inf)


def spread(matches, curve):
    """Standard error of the slope, taking matches as independent."""
    ss = sb = bb = 0.0
    for _, _, a, b, _ in matches:
        g = a - b
        q = curve.points(g)
        v = q * (1 - q)
        ss, sb, bb = ss + v * g * g, sb + v * g, bb + v
    det = ss * bb - sb * sb
    return math.sqrt(bb / det) if det > 1e-9 else math.inf


def miss(rows, key):
    """Average distance between the real and the expected points, weighed by matches."""
    return sum(r["matches"] * abs(r["real"] - r[key]) for r in rows) / sum(r["matches"] for r in rows)


def build(matches, one_sided=0.75, widths=WIDTHS, patience=300, grow=0.0):
    if len(matches) < 100:
        raise BadLog(f"only {len(matches)} matches. It takes at least 100 to say anything, and 1,000 is better")
    matches = sorted(matches, key=lambda m: m[0] or 0.0) if all(m[0] is not None for m in matches) else list(matches)
    cut = len(matches) * 4 // 5
    checked = bands(matches[cut:], fit(matches[:cut]))
    curve = fit(matches)
    error = spread(matches, curve)
    if curve.slope < 2 * error:
        raise BadLog("the ratings in this log do not predict who wins, so a rating gap says nothing about fairness here")
    limit = curve.gap_for(one_sided)
    pools = {}
    for m in matches:
        if m[0] is not None:
            pools.setdefault(m[1], []).append(m)
    queues = [arrivals(p) for p in pools.values()]
    return {"matches": len(matches), "held_back": len(matches) - cut, "curve": curve, "bands": checked,
            "miss": miss(checked, "fitted"), "miss_elo": miss(checked, "elo"), "one_sided": one_sided, "limit": limit,
            "limit_low": limit * curve.slope / (curve.slope + 1.96 * error), "limit_high": limit * curve.slope / (curve.slope - 1.96 * error) if curve.slope > 1.96 * error else math.inf,
            "limit_elo": PLAIN.gap_for(one_sided), "now": sum(abs(m[2] - m[3]) >= limit for m in matches) / len(matches),
            "patience": patience, "grow": grow, "queue": [by_rule(queues, curve, w, patience, one_sided, grow) for w in widths] if queues else []}
