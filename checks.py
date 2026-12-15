"""Small, independent finite tests. No external packages."""

from itertools import combinations_with_replacement, product

from tail import make_tail


def enumerate_one(n, h, g, u):
    allowed = []
    for d in range(-min(h[1], g[1]), min(h[0], g[0]) + 1):
        for z in range(0, min(g[0] - max(d, 0), g[1] + min(d, 0), u) + 1):
            if d or z:
                allowed.append((max(d, 0), max(-d, 0), z))
    D = {}
    for book in combinations_with_replacement(allowed, n):
        cnt = tuple(sum(v > 0 for v in t) for t in zip(*book))
        lots = tuple(map(sum, zip(*book)))
        L = sum(bool(x + z) for x, y, z in book)
        S = sum(bool(y + z) for x, y, z in book)
        D.setdefault((cnt, lots), set()).add((L, S))
    return D


def checked(input_, limits, feasible):
    totals, numbers, T, L, S = input_
    net, gross, u = limits
    rows = make_tail(input_, [], [], limits)
    assert (rows is not None) == feasible
    if rows is None:
        return
    assert len(rows) == T
    for i, amount in enumerate(totals):
        subset = [v for c, *v in rows if c == i]
        assert tuple(map(sum, zip(*subset))) == amount
        assert tuple(sum(t > 0 for t in seq) for seq in zip(*subset)) == numbers[i]
    assert all(
        x * y == 0
        and min(x, y, z) >= 0
        and x + y + z > 0
        and x <= net[0]
        and y <= net[1]
        and x + z <= gross[0]
        and y + z <= gross[1]
        and z <= u
        for c, x, y, z in rows
    )
    assert (
        sum(x + z > 0 for c, x, y, z in rows) == L
        and sum(y + z > 0 for c, x, y, z in rows) == S
    )


def tail_tests():
    test1 = test2 = 0
    for g in product((1, 2, 3), repeat=2):
        for h in product(range(1, g[0] + 1), range(1, g[1] + 1)):
            for cap in range(1, min(g) + 1):
                for n in (1, 2, 3):
                    D = enumerate_one(n, h, g, cap)
                    for a in range(n + 1):
                        for b in range(n - a + 1):
                            for w in range(n - a - b, n + 1):
                                counts = (a, b, w)
                                for v in product(
                                    range(a, a * h[0] + 1),
                                    range(b, b * h[1] + 1),
                                    range(w, w * cap + 1),
                                ):
                                    for L in range(w, n + 1):
                                        S = n + w - L
                                        expected = (L, S) in D.get((counts, v), ())
                                        checked(
                                            ([v], [counts], n, L, S), (h, g, cap), expected
                                        )
                                        test1 += 1
    # For two classes, group totals need not fix how many outright traders
    # belong to each class. Pool over all allocations consistent with both.
    g = (3, 2)
    h = (2, 2)
    cap = 2
    marginal = {}
    for n in (1, 2, 3, 4):
        for data, ls in enumerate_one(n, h, g, cap).items():
            if max(data[0]) <= 2 and sum(data[0]) <= 4:
                marginal.setdefault(data, set()).update((n, nlong, s) for nlong, s in ls)
    keys = sorted(marginal)[::3]
    for (m, v), (p, w) in combinations_with_replacement(keys, 2):
        possible = {
            (n + r, nlong + a, s + b)
            for n, nlong, s in marginal[(m, v)]
            for r, a, b in marginal[(p, w)]
        }
        z = m[2] + p[2]
        for n in range(max(z, m[0] + m[1] + p[0] + p[1]), sum(m) + sum(p) + 1):
            for nlong in range(z, n + 1):
                s = n + z - nlong
                checked(([v, w], [m, p], n, nlong, s), (h, g, cap), (n, nlong, s) in possible)
                test2 += 1
    return test1, test2


def ranks():
    entries = [
        (a, 0, z) if a >= 0 else (0, -a, z)
        for a in (-2, -1, 0, 1, 2)
        for z in (0, 1)
        if a or z
    ]
    entries.extend([(0, 0, 2), (1, 0, 2)])
    tests = 0
    for book in combinations_with_replacement(entries, 9):
        z = sum(v[2] for v in book)
        if z == 0:
            continue
        u = max(v[2] for v in book)
        covered = set()
        total = 0
        for i in (0, 1):
            x = [p[i] for p in book]
            g = [p[i] + p[2] for p in book]
            ids = sorted(range(len(book)), key=x.__getitem__, reverse=True)
            covered.update(ids[:8])
            a, b = (sum(sorted(x, reverse=True)[:k]) for k in (4, 8))
            f, j = (sum(sorted(g, reverse=True)[:k]) for k in (4, 8))
            assert 4 * u >= max(f - a, j - f - b + a) and 8 * u >= j - b
            assert u <= min(
                f - (3 * a + 3) // 4,
                j - a - (3 * (b - a) + 3) // 4,
                f - 3 * ((j - f + 3) // 4),
            )
            total += j - b
        assert sum(book[i][2] for i in covered) <= total
        tests += 1
    return tests


if __name__ == "__main__":
    print("Tail tests, one and two classes", *tail_tests())
    print("Rank tests on nine traders", ranks())
