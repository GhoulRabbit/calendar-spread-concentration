"""Sixteen-place review policies on a book and their disclosure-level guarantees."""

from heapq import heappush, heapreplace
from joint import split, up


def reserves(t, denominator):
    """Include every holder of at least 1/denominator of reportable pairs."""
    point = up(t.z, denominator)
    assert point > 1 and t.l + t.s - t.t > denominator
    # Arguments assume denominator <= 5, so at most four such holders.
    assert 2 <= denominator <= 5
    h = 0
    by_class = max(
        sum((v[2] - n[2]) // (point - 1) for v, n in zip(c.pos, c.n))
        for c in t.candidates
    )
    for k in range(1, min(denominator - 1, by_class) + 1):
        if all(
            s.hi[1] >= k * point + s.lo[2] + split(s.lo[3] - s.lo[2], 4 - k)
            and s.hi[0] >= k * point + split(s.lo[2], 4 - k)
            for s in t.side
        ):
            h = k
    if point > t.bounds()[1]:
        h = 0
    costs = []
    for r in range(h + 1):
        loss = 0
        for n, s in zip((r, h - r), t.side):
            tail = s.hi[3] - s.lo[2]
            loss += tail - split(tail, 4 - n)
        costs.append((loss, r))
    loss, r = min(costs)
    return h, r, loss, sum(s.lo[3] for s in t.side)


def quotas(book, k=8):
    """Two disjoint sets maximizing the sum of the assigned gross positions."""
    rows = sorted(range(len(book)), key=lambda i: book[i][1] - book[i][2])

    def prefix(side, seq):
        out = [0]
        chosen = []
        total = 0
        for i in seq:
            a = book[i][side] + book[i][3]
            if len(chosen) < k:
                heappush(chosen, a)
                total += a
            elif a > chosen[0]:
                total += a - heapreplace(chosen, a)
            out.append(total)
        return out

    left = prefix(2, rows)
    right = prefix(1, reversed(rows))[::-1]
    m = max(range(k, len(rows) - k + 1), key=lambda j: left[j] + right[j])
    short = sorted(rows[:m], key=lambda i: book[i][2] + book[i][3], reverse=True)[:k]
    long = sorted(rows[m:], key=lambda i: book[i][1] + book[i][3], reverse=True)[:k]
    return long, short


def priority(book, point, h, r):
    """Keep the leaders, filling reserve places with any uncovered large holders."""
    net = [
        sorted(range(len(book)), key=lambda i: book[i][s], reverse=True)[:8]
        for s in (1, 2)
    ]
    large = {i for i, row in enumerate(book) if row[3] >= point}
    uncovered = sorted(large - set(net[0]) - set(net[1]))
    for selected, n in zip(net, (r, h - r)):
        for j in range(7, 7 - n, -1):
            if uncovered and selected[j] not in large:
                selected[j] = uncovered.pop()
    assert not uncovered
    return net
