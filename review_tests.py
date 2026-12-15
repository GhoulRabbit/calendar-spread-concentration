"""Independent review-policy tests against exact integer books."""

from itertools import combinations
from random import Random

from books import Side, up
from joint import joint_floors, policy_cap
from screen import priority, quotas, reserves


def selected(book, seats):
    u, v = map(set, seats)
    assert len(u) == len(v) == 8 and not u.intersection(v)
    net = sum(book[i][1] for i in u) + sum(book[i][2] for i in v)
    z = sum(book[i][3] for i in u | v)
    outside = max((row[3] for i, row in enumerate(book) if i not in u | v), default=0)
    return net, z, outside


def exact_gross(book):
    """Value by a second algorithm, independent of the sorted-cut construction."""
    sides = [[row[j] + row[3] for row in book] for j in (1, 2)]
    # If a selected name is below the first 16 on its assigned side, an
    # unused one of those 16 can replace it without loss. Ties are harmless.
    pool = set()
    for side in sides:
        pool.update(sorted(range(len(book)), key=side.__getitem__, reverse=True)[:16])
    value = {(0, 0): 0}
    for i in sorted(pool):
        result = value.copy()
        for (a, b), v in value.items():
            if a < 8:
                result[a + 1, b] = max(result.get((a + 1, b), -1), v + sides[0][i])
            if b < 8:
                result[a, b + 1] = max(result.get((a, b + 1), -1), v + sides[1][i])
        value = result
    return value[8, 8]


def check_review(t, book):
    rows = range(len(book))
    net = [sorted(rows, key=lambda i: -book[i][s])[:8] for s in (1, 2)]
    x0, z0, _ = selected(book, net)
    x, z, outside = selected(book, quotas(book))
    assert x + z == exact_gross(book)
    assert x <= x0 and x + z >= x0 + z0 and z >= z0 and outside <= policy_cap(t)
    for d in (3, 4, 5):
        h, r, loss, floor = reserves(t, d)
        threshold = up(t.z, d)
        assert sum(a[3] >= threshold for a in book) <= h
        chosen = priority(book, threshold, h, r)
        x, z, outside = selected(book, chosen)
        assert x0 >= floor and x >= x0 - loss and z >= z0 and outside < threshold
        for before, after in zip(net, chosen):
            assert before[:8 - h] == after[:8 - h]


def exact_side(book, s):
    xs = sorted((row[s] for row in book), reverse=True)
    gs = sorted((row[s] + row[3] for row in book), reverse=True)
    val = tuple(sum(a[:k]) for a in (gs, xs) for k in (4, 8))
    return Side(val, val)


def checks():
    rng = Random(20261215)
    # Direct enumeration of every 2+2 allocation on each small book.
    for _ in range(250):
        raw = [(rng.randrange(-25, 26), rng.randrange(0, 40)) for _ in range(8)]
        b = [(0, max(d, 0), max(-d, 0), z) for d, z in raw]
        def value(L, S):
            return sum(b[i][1] + b[i][3] for i in L) + sum(b[i][2] + b[i][3] for i in S)
        pool = set(range(8))
        assert value(*quotas(b, 2)) == max(
            value(a, c) for a in combinations(pool, 2) for c in combinations(pool - set(a), 2)
        )
    # Distinct names on the two net lists. Vary ties, dispersion and tail sizes.
    for j in range(4000):
        scale = rng.choice((2, 5, 50, 500))
        cap = rng.choice((2, 7, 50, 2000))
        rows = [
            (0, x if s == 1 else 0, x if s == 2 else 0, rng.randint(0, cap))
            for s in (1, 2)
            for x in (rng.randint(1, scale) for _ in range(rng.randint(8, 18)))
        ]
        rows += [(0, 0, 0, rng.randint(1, cap)) for _ in range(j % 5)]
        rng.shuffle(rows)
        sides = [exact_side(rows, s) for s in (1, 2)]
        total = sum(x[3] for x in rows)
        lo, floor = joint_floors(sides, total)
        net = [sorted(range(len(rows)), key=lambda i: -rows[i][s])[:8] for s in (1, 2)]
        x0, z0, _ = selected(rows, net)
        x, z, outside = selected(rows, quotas(rows))
        assert max(x[3] for x in rows) >= lo and total - z0 >= floor
        assert x <= x0 and x + z >= x0 + z0 and z >= z0
        assert outside <= min((s.lo[1] - s.lo[0]) // 4 for s in sides)
    return 250, 4000
