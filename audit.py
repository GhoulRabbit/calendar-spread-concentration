"""Check a proposed integer book against source fields, independently of its construction."""

from decimal import Decimal


def assess(raw, book, kind):
    number = raw.r
    oi = int(number[2])
    assert len(book) == int(number[19])
    sizes = [[0] * 3 for _ in range(4)]
    counts = [[0] * 3 for _ in range(4)]
    for c, x, y, z in book:
        assert all(type(e) is int for e in (c, x, y, z))
        assert c in range(4) and min(x, y, z) >= 0 and x * y == 0 and x + y + z > 0
        assert x + y + 2 * z <= oi
        for j, value in enumerate((x, y, z)):
            sizes[c][j] += value
            counts[c][j] += int(value > 0)
    assert sum(sizes, []) == [int(t) for t in number[3:15]]
    for n, f in zip(sum(counts, []), number[20:32]):
        assert (0 <= n <= 3) if f == "." else n == int(f)
    screen = set()
    concentrations = []
    near = 0
    for i in (0, 1):
        net = [p[i + 1] for p in book]
        gross = [e + p[3] for e, p in zip(net, book)]
        assert sum(gross) == int(number[15 + i])
        assert sum(gross) + int(number[17 + i]) == oi
        assert sum(e > 0 for e in gross) == int(number[32 + i])
        leaders = sorted(range(len(book)), key=net.__getitem__, reverse=True)
        assert net[leaders[7]] > net[leaders[8]]
        screen.update(leaders[:8])
        for vals, start in ((gross, 34), (net, 38)):
            ordered = sorted(vals, reverse=True)
            for k, j in ((4, 0), (8, 2)):
                concentration = sum(ordered[:k])
                tick = Decimal(number[start + i + j]) * 10
                assert tick == int(tick)
                d = abs(2000 * concentration - 2 * int(tick) * oi)
                assert d < oi or (not raw.strict and d == oi)
                near += int(d == oi)
                concentrations.append(concentration)
    assert len(screen) == 16
    clear(book, oi, int(number[17]), int(number[18]))
    missed = [p[3] for j, p in enumerate(book) if j not in screen]
    extreme = max(v[3] for v in book)
    lower, upper, floor = raw.bounds()
    assert lower <= extreme <= upper and sum(missed) >= floor
    if kind == "low":
        assert extreme == lower
    if kind == "high":
        assert max(missed) == upper
    if kind == "miss":
        assert sum(missed) == floor
    return near, min(x + y + z for c, x, y, z in book), tuple(concentrations)


def clear(book, oi, unreported_long, unreported_short):
    # Whole residual sides can each be split into any number of one-way holders.
    groups = []
    data = [(x + z, y + z) for c, x, y, z in book]
    data.extend([(unreported_long, 0), (0, unreported_short)])
    for a, b in sorted(data, key=sum, reverse=True):
        for j, (x, y) in enumerate(groups):
            if x + y + a + b <= oi:
                groups[j] = (x + a, y + b)
                break
        else:
            groups.append((a, b))
    assert len(groups) <= 3
    groups.extend([(0, 0)] * (3 - len(groups)))
    L, S = zip(*groups)
    a = max(0, S[1] - L[2], L[0] - S[2])
    matrix = [
        (0, a, L[0] - a),
        (S[0] + S[1] - L[2] - a, 0, S[2] - L[0] + a),
        (L[2] - S[1] + a, S[1] - a, 0),
    ]
    assert tuple(map(sum, matrix)) == L and tuple(map(sum, zip(*matrix))) == S
    assert all(min(row) >= 0 for row in matrix)


def recompute(row, strict=False, radius="0.05"):
    """An alternate calculation from decimal percentages and missing-count flags."""
    from math import ceil, floor

    oi = int(row[2])
    left = []
    right = []
    for field in row[34:42]:
        p = Decimal(field)
        a = (p - Decimal(radius)) * oi / 100
        b = (p + Decimal(radius)) * oi / 100
        left.append(floor(a) + 1 if strict else ceil(a))
        right.append(ceil(b) - 1 if strict else floor(b))
    z = sum(int(row[j]) for j in (5, 8, 11, 14))
    paired = int(row[32]) + int(row[33]) - int(row[19])
    low = [0]
    high = [z + 1 - paired]
    outside = z
    full = []
    for i in (0, 1):
        low.extend(
            [
                ceil(Decimal(left[i] - right[i + 4]) / 4),
                ceil(Decimal(left[i + 2] - right[i + 6]) / 8),
                ceil(Decimal(left[i + 2] - right[i] - right[i + 6] + left[i + 4]) / 4),
            ]
        )
        high.extend(
            [
                floor(right[i] - Decimal(3 * left[i + 4]) / 4),
                floor(right[i + 2] - Decimal(left[i + 4] + 3 * left[i + 6]) / 4),
            ]
        )
        full.append(right[i] - 3 * ceil(Decimal(left[i + 2] - right[i]) / 4))
        outside -= right[i + 2] - left[i + 6]
    for j in (5, 8, 11, 14):
        qty = int(row[j])
        count = 3 if row[j + 17] == "." else int(row[j + 17])
        if qty:
            low.append(ceil(Decimal(qty) / count))
    if "." not in row[20:32] and sum(map(int, row[20:32])) - paired == int(row[19]):
        high.append(max(full) - 1)
    return max(low), min(*high, *full), max(0, outside)
