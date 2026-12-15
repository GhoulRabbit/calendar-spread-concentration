"""Completion of an integer book below fixed ceilings. No solvers."""


def pieces(total, n):
    if not n:
        assert total == 0
        return []
    q, r = divmod(total, n)
    return [q + 1] * r + [q] * (n - r)


def grant(total, caps):
    # fills as equally as possible
    if not caps:
        assert total == 0
        return []
    assert total <= sum(caps)
    lo, hi = 0, max(caps)
    while lo < hi:
        i = (lo + hi + 1) // 2
        if sum(min(i, c) for c in caps) <= total:
            lo = i
        else:
            hi = i - 1
    vals = [min(c, lo) for c in caps]
    slack = total - sum(vals)
    for j, c in enumerate(caps):
        if vals[j] < c and slack:
            vals[j] += 1
            slack -= 1
    assert not slack
    return vals


def make_tail(report, heads, classes, limits):
    # report = group holdings, group counts, total, gross longs, gross shorts
    totals, numbers, T, L, S = report
    net, gross, u = limits
    cap = min(u, *gross)
    if cap < 1:
        return
    q = [list(row) for row in totals]
    m = [list(row) for row in numbers]
    for vals, c in zip(heads, classes):
        T -= 1
        L -= int(vals[0] + vals[2] > 0)
        S -= int(vals[1] + vals[2] > 0)
        for i, v in enumerate(vals):
            q[c][i] -= v
            m[c][i] -= int(v > 0)
    h = [min(a, b) for a, b in zip(net, gross)]
    P = sum(row[0] for row in m) + sum(row[2] for row in m) - L
    N = sum(row[1] for row in m) + sum(row[2] for row in m) - S
    if P < 0 or N < 0 or L + S - T != sum(row[2] for row in m):
        return
    # Frontiers of feasible counts (paired net longs, paired net shorts).
    front = []
    for Q, M in zip(q, m):
        if any(t < 0 or b < t or (t == 0 and b > 0) for t, b in zip(M, Q)):
            return
        if Q[2] > M[2] * cap:
            return
        losses = []
        for i in (0, 1):
            size, amount = M[i], Q[i]
            room = size * h[i] - amount
            if room < 0:
                return
            kmax = min(size, M[2], P if i == 0 else N)
            if gross[i] == h[i]:
                kmax = min(kmax, room)
            diff = gross[i] - h[i]
            smaller = min(cap, gross[i] - 1)
            losses.append(
                [max((cap - smaller) * k, (cap - diff) * k - room) for k in range(kmax + 1)]
            )
        excess = M[2] * cap - Q[2]
        f = []
        j = len(losses[1]) - 1
        for i, loss in enumerate(losses[0]):
            j = min(j, M[2] - i)
            while j >= 0 and loss + losses[1][j] > excess:
                j -= 1
            if j < 0:
                break
            f.append(j)
        if not f:
            return
        front.append(f)
    # Max-plus convolution with one back-pointer for each feasible count.
    d = [0]
    opt = []
    for f in front:
        dnew = []
        best = []
        for a in range(min(P + 1, len(f) + len(d) - 1)):
            v, k = max(
                (d[a - j] + f[j], j) for j in range(max(0, a - len(d) + 1), min(a + 1, len(f)))
            )
            dnew.append(v)
            best.append(k)
        opt.append(best)
        d = dnew
    if len(d) <= P or d[P] < N:
        return
    kp = P
    kk = []
    for i in reversed(range(len(q))):
        p = opt[i][kp]
        kp -= p
        kk.append(p)
    kk = kk[::-1]
    nn = grant(N, [front[i][p] for i, p in enumerate(kk)])
    rows = []
    for c, (p, w) in enumerate(zip(kk, nn)):
        Q, M = q[c], m[c]
        k0 = M[2] - p - w
        zs = [cap] * k0
        legs = []
        # Start at the endpoint in the proof. Move toward balanced directional
        # sizes if the unused spread capacity permits this.
        both = [p, w]
        avs = [max(both[i], Q[i] - (M[i] - both[i]) * h[i]) for i in range(2)]

        def room(i, a):
            return min(both[i] * cap, both[i] * gross[i] - a)

        unused = k0 * cap + sum(room(i, a) for i, a in enumerate(avs)) - Q[2]
        for i, k in enumerate(both):
            target = min(k * Q[i] // max(1, M[i]), k * min(h[i], gross[i] - 1))
            av = min(target, k * gross[i] - room(i, avs[i]) + unused)
            assert av >= avs[i]
            unused -= room(i, avs[i]) - room(i, av)
            x = pieces(av, k)
            assert all(1 <= a <= h[i] for a in x)
            zs.extend(min(cap, gross[i] - v) for v in x)
            legs.append(x)
            for a in pieces(Q[i] - av, M[i] - k):
                rows.append((c, a if not i else 0, a if i else 0, 0))
        s = iter(grant(Q[2], zs))
        for _ in range(k0):
            rows.append((c, 0, 0, next(s)))
        for i, vals in enumerate(legs):
            for a in vals:
                rows.append((c, a if not i else 0, a if i else 0, next(s)))
    return [(c, *v) for c, v in zip(classes, heads)] + rows
