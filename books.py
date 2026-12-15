"""Endpoint certificates for aggregate futures positions."""

from dataclasses import dataclass
from fractions import Fraction

from tail import make_tail, pieces


def up(a, b=4):
    return -(-a // b)


@dataclass(frozen=True)
class Side:
    # Minimum and maximum for G_4,G_8,X_4,X_8, in this order.
    lo: tuple
    hi: tuple


def read_bin(printed, oi, strict, width=1):
    d = Fraction(printed) * 10
    assert d.denominator == 1
    d = int(d)
    return up((2 * d - width) * oi + int(strict), 2000), (
        (2 * d + width) * oi - int(strict)
    ) // 2000


class Release:
    def __init__(self, row, strict=False, width=1):
        self.r = row
        self.date, self.code = row[:2]
        self.oi = int(row[2])
        self.pos = [list(map(int, row[i : i + 3])) for i in (3, 6, 9, 12)]
        self.z = sum(a[2] for a in self.pos)
        self.full = "." not in row[20:32]
        self.n = [
            [int(a) if a != "." else None for a in row[i : i + 3]] for i in (20, 23, 26, 29)
        ]
        self.t, self.l, self.s = map(int, (row[19], row[32], row[33]))
        self.strict = strict
        self.width = width
        self.side = []
        for a in (0, 1):
            b = [read_bin(row[i + a], self.oi, strict, width) for i in (34, 36, 38, 40)]
            self.side.append(Side(*zip(*b)))
        assert self.z > 0
        for a in (0, 1):
            assert sum(p[a] for p in self.pos) + self.z == int(row[15 + a])
            assert int(row[15 + a]) + int(row[17 + a]) == self.oi
        if self.full:
            assert self.l + self.s - self.t == sum(a[2] for a in self.n)
            self.pure = self.t - sum(sum(a[:2]) for a in self.n)
            assert self.pure >= 0

    def bounds(self):
        lower = [0]
        upper = [self.z - (self.l + self.s - self.t - 1)]
        missed = self.z
        forced_extra = []
        for s in self.side:
            a, b, c, d = s.lo
            A, B, C, D = s.hi
            lower.extend([up(a - C), up(b - D, 8), up(b - A - D + c)])
            upper.extend([A - up(3 * c), B - c - up(3 * (d - c)), A - 3 * up(b - A)])
            forced_extra.append(A - 3 * up(b - A))
            missed -= B - d
        for v, n in zip(self.pos, self.n):
            if v[2]:
                lower.append(up(v[2], n[2] if n[2] else 3))
        if self.full and self.pure == 0:
            upper.append(max(forced_extra) - 1)
        return max(lower), min(upper), max(0, missed)


def head(raw, kind, tilted=False):
    # side cuts as (X4,X8,G4,G8); the certificate checker re-sorts every row
    # independently, including all opposite-side gross entries.
    low, high, miss = raw.bounds()
    cuts = []
    for side in raw.side:
        a, b, c, d = side.lo
        A, B, C, D = side.hi
        if kind == "low":
            diff8 = max(0, b - D, a - C)
            x8 = min(D, B - diff8)
            g8 = x8 + diff8
            diff4 = max(a - C, 0, diff8 - 4 * low)
            x4 = min(C, A - diff4)
            g4 = x4 + diff4
        elif kind == "high":
            x8 = d
            g8 = min(B, A + 4 * ((A - high) // 3))
            x4 = c
            if g8 - A <= x8 - x4 + 2:
                x4 = min(C, x4 + (x8 - x4) % 4)
            g4 = min(A, g8 - x8 + x4)
        elif kind == "miss":
            x8 = d
            g8 = B
            x4 = max(c, a - g8 + x8)
            g4 = min(A, x4 + g8 - x8)
        else:
            raise ValueError(kind)
        if not (a <= g4 <= A and b <= g8 <= B and c <= x4 <= C and d <= x8 <= D):
            return
        if not (
            x4 // 4 >= up(x8 - x4) > 0
            and g4 // 4 >= up(g8 - g4) > 0
            and g4 >= x4
            and g8 - g4 >= x8 - x4
        ):
            return
        cuts.append((x4, x8, g4, g8))
    rows = []
    net = []
    gross = []
    extra = None
    if kind == "high":
        if not raw.pure:
            slack = [
                min(f - up(3 * a), g - a - up(3 * (b - a)), f - 3 * up(g - f)) - high
                for a, b, f, g in cuts
            ]
            extra = slack.index(max(slack))
            if max(slack) < 1:
                return
        rows.append((int(extra == 0), int(extra == 1), high))
    for side, (a, b, f, g) in enumerate(cuts):
        b -= a
        g -= f
        if kind == "high":
            w = high + int(extra == side)
            f -= w
            t = max(up(b), a - f)
            if w < up(g) or t > min(f // 3, a // 4, g - up(3 * b)):
                return
            v = max(up(g), t)
            xs = pieces(a - t, 3) + [t] + pieces(b, 4)
            gs = pieces(f, 3) + [v] + pieces(g - v, 3) + [xs[-1]]
        else:
            xs = pieces(a, 4) + pieces(b, 4)
            gs = pieces(f, 4) + pieces(g, 4)
            # Optional asymmetric head: shift outright shorts to one name,
            # allowing the other three to carry more of the paired volume.
            if tilted and side == 1:
                cap = low if kind == "low" else high
                spare = max(0, f - a - 3 * cap)
                attached = pieces(f - a - spare, 3) + [spare]
                big = xs[0] + 3 * (xs[3] - xs[4]) // 2
                xs[:4] = pieces(a - big, 3) + [big]
                gs[:4] = [x + z for x, z in zip(xs, attached)]
                if min(gs[:4]) < gs[4]:
                    return
        net.append(xs[-1] - 1)  # strict gap before rank nine
        gross.append(gs[-2 if kind == "high" else -1])
        if min(net) < 1 or any(x > q for x, q in zip(xs, gs)):
            return
        rows.extend((x, 0, q - x) if side == 0 else (0, x, q - x) for x, q in zip(xs, gs))
    cap = low if kind == "low" else high
    offset = int(kind == "high")
    if any(r[2] > cap for r in rows):
        return
    for j, r in enumerate(rows[offset:]):
        if r[2] > gross[1 - j // 8]:
            return
    return rows, (net, gross, cap)


def attempt(raw, kind, tilted):
    trial = head(raw, kind, tilted)
    if not trial:
        return
    H, limits = trial
    h, g, u = limits
    caps = [*h, min(u, *g)]
    report = (raw.pos, raw.n, raw.t, raw.l, raw.s)
    # Greedy head assignment proposes a certificate. Failure is inconclusive.
    if tilted:
        H.sort(key=lambda v: (-v[2], -sum(v)))
    else:
        H.sort(key=lambda v: -sum(v))
    q = [a[:] for a in raw.pos]
    m = [a[:] for a in raw.n]
    cats = []
    for v in H:
        candidates = []
        for c, original in enumerate(q):
            a = [x - y for x, y in zip(original, v)]
            b = [x - int(y > 0) for x, y in zip(m[c], v)]
            if any(n < 0 or t < n or t > n * r for t, n, r in zip(a, b, caps)):
                continue
            cost = sum(Fraction(x, max(1, y)) for x, y in zip(v, original))
            candidates.append((cost, c, a, b))
        if not candidates:
            return
        _, c, a, b = min(candidates)
        q[c] = a
        m[c] = b
        cats.append(c)
    return make_tail(report, H, cats, limits)


def certificate(raw, kind):
    if not raw.full:
        return
    for plan in [False, True]:
        ans = attempt(raw, kind, plan)
        if ans is not None:
            return ans
