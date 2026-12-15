"""Public-data bounds and synthetic endpoint books. No optimizer required."""

from functools import cached_property
from itertools import product
from pathlib import Path
import json

from books import Release, certificate, up
from tail import make_tail

HERE = Path(__file__).resolve().parent
SEEDS = json.loads((HERE / "heads.json").read_text(encoding="utf-8"))
KINDS = ("low", "high", "miss")


def split(total, take):
    """Minimum first-take sum among four ordered integers of given total."""
    q, r = divmod(total, 4)
    return take * q + min(take, r)


def schedules(t):
    """Enumerate count arrays satisfying necessary incidence constraints."""
    if t.full:
        yield t
        return
    choices = []
    for j, f in enumerate(t.r[20:32]):
        q = t.pos[j // 3][j % 3]
        choices.append([int(f)] if f != "." else (range(1, min(q, 3) + 1) if q else [0]))
    for counts in product(*choices):
        a, b, z = [sum(counts[k::3]) for k in range(3)]
        if z != t.l + t.s - t.t:
            continue
        p, n = a + z - t.l, b + z - t.s
        if min(p, n) < 0 or p + n > z:
            continue
        x, y, w = counts[0::3], counts[1::3], counts[2::3]
        if p > sum(map(min, x, w)) or n > sum(map(min, y, w)):
            continue
        if p + n > sum(min(u + v, h) for u, v, h in zip(x, y, w)):
            continue
        yield Release(t.r[:20] + list(map(str, counts)) + t.r[32:], t.strict, t.width)


def joint_floors(sides, z):
    """Two cross-side restrictions. The rank-count minimizations are separate."""
    gap = [s.lo[0] - s.hi[2] for s in sides]
    mid = [max(0, s.lo[3] - s.hi[2]) for s in sides]
    cap = [s.hi[1] - s.lo[0] for s in sides]
    bottom = [t // 4 for t in cap]
    simple = z - sum(s.hi[1] - s.lo[3] for s in sides)
    floor_m = []
    slack = []
    for k in product(range(5), repeat=2):
        h = min(4, sum(k))
        if not h and any(gap[i] > cap[1 - i] for i in range(2)):
            continue
        spread = [gap[i] + k[i] * up(mid[i]) for i in range(2)]
        tests = [up(v) for v in spread]
        for i, v in enumerate(spread):
            if v > cap[1 - i]:
                tests.append(up(v - cap[1 - i] + split(mid[1 - i], h), h))
        floor_m.append(max(tests))
        cost = [
            spread[i] - k[i] * bottom[i] - (4 - k[i]) * bottom[1 - i]
            for i in range(2)
        ]
        slack.append(max(0, *cost))
    return min(floor_m), max(0, simple + min(slack))


def group_cap(c):
    """Try each possible class of a largest holder."""
    ceilings = []
    for a, (v, n) in enumerate(zip(c.pos, c.n)):
        if not n[2]:
            continue
        tests = [v[2] - n[2] + 1]
        for b, (w, m) in enumerate(zip(c.pos, c.n)):
            if b == a or not 1 <= m[2] <= 3:
                continue
            for side in c.side:
                g, x4, x8 = side.hi[1], side.lo[2], side.lo[3]
                net = x4 + split(x8 - x4, 3 - m[2])
                tests.append(g - net - w[2])
        ceilings.append(min(tests))
    return max(ceilings)


def policy_cap(t):
    return min((s.hi[1] - s.lo[0]) // 4 for s in t.side)


class Panel(Release):
    @cached_property
    def candidates(self):
        vals = list(schedules(self))
        assert vals and min(sum(n[j] for n in t.n) for t in vals for j in (0, 1)) >= 8
        return vals

    @cached_property
    def joint(self):
        return joint_floors(self.side, self.z)

    @cached_property
    def outer(self):
        return Release.bounds(self)

    @cached_property
    def options(self):
        floor, outside = self.joint
        opts = []
        for c in self.candidates:
            lo, hi, _ = Release.bounds(c)
            opts.append((c, (max(floor, lo), min(hi, group_cap(c)), outside)))
        return opts

    @cached_property
    def sharp(self):
        return (
            min(v[0] for _, v in self.options),
            max(v[1] for _, v in self.options),
            self.joint[1],
        )

    def bounds(self):
        return self.sharp

    def witness(self, kind):
        which = KINDS.index(kind)
        key = f"{self.date} {self.code} {kind}"
        if self.strict and key + " strict" in SEEDS:
            key += " strict"
        for c, values in self.options:
            if values[which] != self.sharp[which]:
                continue
            if key in SEEDS:
                counts, rows, limits = SEEDS[key]
                if counts != c.n:
                    continue
                book = make_tail(
                    (c.pos, c.n, c.t, c.l, c.s),
                    [r[1:] for r in rows],
                    [r[0] for r in rows],
                    limits,
                )
            else:
                # Head construction uses the conventional one-side bounds.
                # When the joint inequalities bind we supply a head instead.
                proposal = Release(c.r, self.strict, self.width) if c is self else c
                book = certificate(proposal, kind)
            if book is not None:
                return book
        raise AssertionError((key, self.sharp))
