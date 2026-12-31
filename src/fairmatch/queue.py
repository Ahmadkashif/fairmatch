"""A made-up queue: players arrive as the log says, and we pair them under different rules."""
import heapq
import random


def arrivals(matches, blur=600, seed=1):
    """Two arrivals for each match with a time. Each is moved at random by up to `blur` seconds, so that the two
    players of a real match don't turn up together and simply find each other again."""
    rng = random.Random(seed)
    out = [(t + rng.uniform(-blur, blur), r) for t, _, a, b, _ in matches if t is not None for r in (a, b)]
    return sorted(out)


def simulate(players, width, patience, grow=0.0):
    """Pair players whose ratings differ by at most the width, closest first. The width grows by `grow` points for
    each second of waiting, and both players must accept the gap. A player leaves after `patience` seconds.
    Returns the gaps of the pairs, the wait of every paired player, and how many left."""
    waiting, ready, gaps, waits = {}, [], [], []

    def run(until):
        while ready and ready[0][0] <= until:
            at, gap, i, j = heapq.heappop(ready)
            if i in waiting and j in waiting:
                gaps.append(gap)
                waits.extend((at - players[i][0], at - players[j][0]))
                del waiting[i], waiting[j]

    for i, (t, rating) in enumerate(players):
        run(t)
        for j in [j for j, end in waiting.items() if end < t]:
            del waiting[j]
        for j, end in waiting.items():
            gap = abs(rating - players[j][1])
            # the newcomer has waited less, so their width decides
            at = t if gap <= width else t + (gap - width) / grow if grow > 0 else None
            if at is not None and at <= end:
                heapq.heappush(ready, (at, gap, i, j))
        waiting[i] = t + patience
    run(float("inf"))
    return gaps, waits, len(players) - len(waits)


def by_rule(pools, curve, width, patience, one_sided, grow=0.0):
    """Run every pool on its own and add them up. The wait is the average over all players, and one who left waited `patience`."""
    gaps, waited, players, left = [], 0.0, 0, 0
    for p in pools:
        g, w, out = simulate(p, width, patience, grow)
        gaps += g
        waited += sum(w) + out * patience
        players += len(p)
        left += out
    fav = [max(p, 1 - p) for p in (curve.points(g, side=False) for g in gaps)]
    n = len(fav) or 1
    return {"width": width, "matches": len(gaps), "left": left / players, "wait": waited / players,
            "one_sided": sum(p >= one_sided for p in fav) / n, "favourite": sum(fav) / n}
