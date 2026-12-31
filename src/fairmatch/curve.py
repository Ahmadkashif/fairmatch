"""Expected points from a rating gap, fitted to what really happened."""
import math
from collections import defaultdict
from dataclasses import dataclass

ELO = math.log(10) / 400

def logistic(z):
    return 1 / (1 + math.exp(-z)) if z >= 0 else 1 - 1 / (1 + math.exp(z))


@dataclass(frozen=True)
class Curve:
    slope: float = ELO      # weight of one rating point
    side: float = 0.0       # head start of side A, on the same scale

    def points(self, gap, side=True):
        """Expected points for A when A is rated `gap` above B. side=False leaves out the head start of side A."""
        return logistic(self.slope * gap + (self.side if side else 0.0))

    def gap_for(self, share):
        """The rating gap at which the favourite is expected to take this share of the points, or None if it never does."""
        if share <= 0.5:
            return 0.0
        if self.slope <= 0:
            return None
        return math.log(share / (1 - share)) / self.slope


PLAIN = Curve()


def group(matches):
    cells = defaultdict(lambda: [0, 0.0])
    for _, _, a, b, p in matches:
        c = cells[round(a - b)]
        c[0] += 1
        c[1] += p
    return cells


def loss(curve, cells):
    """Average log loss for each match. Draws count as half a win and half a loss."""
    total = n = 0
    for gap, (count, points) in cells.items():
        p = min(1 - 1e-12, max(1e-12, curve.points(gap)))
        total -= points * math.log(p) + (count - points) * math.log(1 - p)
        n += count
    return total / n


def fit(matches):
    """Newton's method for the slope and the head start. A very small pull keeps tiny logs from running away."""
    s = b = 0.0
    data = [(g / 400, n, p) for g, (n, p) in group(matches).items()]
    for _ in range(50):
        gs, gb, hss, hsb, hbb = 1e-3 * s, 1e-3 * b, 1e-3, 0.0, 1e-3
        for x, n, p in data:
            q = logistic(s * x + b)
            e, v = n * q - p, n * q * (1 - q)
            gs += e * x; gb += e; hss += v * x * x; hsb += v * x; hbb += v
        det = hss * hbb - hsb * hsb
        ds, db = (hbb * gs - hsb * gb) / det, (hss * gb - hsb * gs) / det
        size = max(1.0, abs(ds), abs(db))
        s, b = s - ds / size, b - db / size
        if abs(ds) + abs(db) < 1e-10:
            break
    return Curve(s / 400, b)


def bands(matches, curve, edges=(0, 50, 100, 150, 200, 300, 400, 600, math.inf)):
    """By rating gap: matches, the points the higher side really took, and what the fitted curve and plain Elo expect."""
    rows = []
    for lo, hi in zip(edges, edges[1:]):
        n = real = ours = elo = 0
        for _, _, a, b, p in matches:
            g = a - b
            if lo <= abs(g) < hi:
                up = g >= 0
                n += 1
                real += p if up else 1 - p
                q, e = curve.points(g), PLAIN.points(g)
                ours += q if up else 1 - q
                elo += e if up else 1 - e
        if n:
            rows.append({"from": lo, "to": hi, "matches": n, "real": real / n, "fitted": ours / n, "elo": elo / n})
    return rows
