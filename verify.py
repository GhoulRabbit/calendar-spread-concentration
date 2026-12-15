"""Offline, standard-library replication. See REPLICATION.md."""

import argparse
import csv
import io
import sys
from collections import Counter
from fractions import Fraction as F
from statistics import median

# Keep an offline verification run read-only, including local imports.
# ruff: noqa: E402
sys.dont_write_bytecode = True

from audit import assess
from books import up
from joint import Panel, KINDS, policy_cap
from second import independent
from screen import reserves
from review_tests import check_review, checks
from history import comparison
from checks import ranks, tail_tests
from source import CORE, HERE, MARKETS, digest

INPUT_SHA = "ed5f789ffa395768416c2128588a24a2e56e0dd1f090dc2af18da44aa1d8f781"


def grouped(data, year="", code=""):
    return [a for a in data if a.date.startswith(str(year)) and (not code or a.code == code)]


def metrics(t):
    lo, hi, out = t.bounds()
    naive = max(max(up(s.lo[0] - s.hi[2]), up(s.lo[1] - s.hi[3], 8)) for s in t.side)
    trivial = min(t.z, min(s.hi[0] for s in t.side))
    behind = max(s.hi[1] - s.lo[3] for s in t.side)
    return lo, hi, out, naive, trivial, behind


def weekly(records):
    text = io.StringIO()
    w = csv.writer(text, lineterminator="\n")
    w.writerow(
        [
            "date",
            "code",
            "paired",
            "complete",
            "M_lower",
            "M_upper",
            "missed_floor",
            "prefix_lower",
            "gross_only_upper",
            "leader_cap",
            "missed_floor_wide",
            "strict_M_lower",
            "strict_M_upper",
            "strict_missed_floor",
            "simple_lower", "simple_upper", "simple_missed",
            "assignment_cap",
            *[f"{k}_{d}" for d in (3, 4, 5) for k in ("seats", "long_seats", "loss", "net_floor")],
        ]
    )
    count = boundary = changed = 0
    differences = [0, 0, 0]
    for t in records:
        lo, hi, out, prefix, simple, cap = metrics(t)
        strict = Panel(t.r, strict=True)
        conservative = Panel(t.r, width=2).bounds()
        assert t.bounds() == independent(t.r)
        assert strict.bounds() == independent(t.r, strict=True)
        assert conservative == independent(t.r, radius="0.10")
        assert 0 <= conservative[0] <= lo <= hi <= conservative[1] <= t.z
        assert conservative[2] <= out <= t.z
        assert hi <= simple and prefix <= lo
        w.writerow(
            [
                t.date,
                t.code,
                t.z,
                int(t.full),
                lo,
                hi,
                out,
                prefix,
                simple,
                cap,
                conservative[2],
                *strict.bounds(),
                *t.outer,
                policy_cap(t),
                *[x for d in (3, 4, 5) for x in reserves(t, d)],
            ]
        )
        differences = [
            max(e, abs(a - b)) for e, a, b in zip(differences, t.bounds(), strict.bounds())
        ]
        changed += int(t.bounds() != strict.bounds())
        for row in [t] + ([strict] if t.side != strict.side else []):
            for k in KINDS:
                book = row.witness(k)
                assert book is not None, (row.date, row.code, k)
                assess(row, book, k)
                check_review(row, book)
                if row.strict:
                    boundary += 1
                else:
                    count += 1
    print("Endpoint books, all rows", count, "additional strict-bin checks", boundary)
    print("Any endpoint changed under strict bins", changed, "maximum changes", *differences)
    return text.getvalue()


def share(t, i):
    return F(metrics(t)[i], t.z)


def pct(v):
    return f"{100 * float(v):.2f}"



def policy_table(records):
    out = []
    for d in (3, 4, 5):
        hh = [reserves(t, d) for t in records]
        # Round preservation guarantees down, including the median.
        def lower_share(value):
            return f"{int(value * 10000) / 100:.2f}"
        preserved = [F(x - l, x) for h, r, l, x in hh]
        out.append(" & ".join([
            "$1/" + str(d) + "$",
            str(sum(d * t.bounds()[1] >= t.z for t in records)),
            str(sum(d * policy_cap(t) >= t.z for t in records)),
            str(sum(h <= 1 for h, *_ in hh)),
            lower_share(min(preserved)),
            lower_share(median(preserved)),
        ]) + r"\\")
    return [r"\newcommand{\ReserveRows}{%", *out, "}"]


def policy_stats(records):
    constrained = [t for t in records if 4 * t.bounds()[1] >= t.z]
    assert len(constrained) == 461
    mandatory = [t for t in constrained if 4 * metrics(t)[5] < t.z]
    assert len(mandatory) == 98 and all(4 * t.sharp[0] < t.z for t in records)
    assert sum(2 * t.outer[2] > t.z for t in records) == 594
    print("Quarter position possible, necessarily outside if present", len(mandatory))
    assert all(4 * policy_cap(t) < t.z and policy_cap(t) < t.sharp[1] for t in records)
    print("Assignment cap min, median, max %", *[
        pct(f(F(policy_cap(t), t.z) for t in records)) for f in (min, median, max)
    ])
    print("Median net omission ceiling %", pct(median(share(t, 1) for t in records)))
    print("Improved L, U, B", *[
        sum(t.bounds()[k] != t.outer[k] for t in records) for k in range(3)
    ])
    print("Changed reports", sum(t.bounds() != t.outer for t in records))
    print("M lower exceeds prefix with old formula", sum(t.outer[0] > metrics(t)[3] for t in records))
    for d in (3, 4, 5):
        vals = [reserves(t, d) for t in records]
        print("Denominator", d, "reserve counts", sorted(Counter(x[0] for x in vals).items()))
        print("Retention >= 95%, >= 90%", *[
            sum(100 * loss <= (100 - threshold) * floor for _, _, loss, floor in vals)
            for threshold in (95, 90)
        ])
    for rad in (1, 2):
        obs = [Panel(t.r, width=rad) for t in records]
        print("Radius", rad, "double-tick units, cap below a quarter",
            sum(4 * policy_cap(t) < t.z for t in obs),
            "quarter ceiling possible by formulas", sum(4 * t.bounds()[1] >= t.z for t in obs))
    for day, code in [("2025-03-25", "020601"), ("2025-12-30", "042601"), ("2025-08-26", "020601"),
                      ("2025-09-23", "134742"), ("2026-10-13", "020604")]:
        t = next(t for t in records if t.date == day and t.code == code)
        print(day, code, t.z, t.outer, t.sharp, metrics(t)[5], policy_cap(t), reserves(t, 4))


def tables(records):
    z = []
    z.append(r"\newcommand{\Products}{%")
    for code, label in MARKETS.items():
        group = grouped(records, code=code)
        complete = sum(t.full for t in group)
        q = grouped(group, 2025)
        qq = grouped(group, 2026)
        z.append(
            " & ".join(
                [
                    label,
                    str(complete),
                    pct(median(share(t, 2) for t in group)),
                    str(sum(share(t, 2) > F(1, 2) for t in q)),
                    str(sum(share(t, 2) > F(1, 2) for t in qq)),
                    pct(median(share(t, 0) for t in group)),
                    pct(median(share(t, 1) for t in group)),
                ]
            )
            + r"\\"
        )
    z.append("}")
    z.append(r"\newcommand{\MainRows}{%")
    for code in CORE:
        group = grouped(records, 2025, code)
        for desc, i in [
            ("Minimum missed", 2),
            ("Smallest possible $M$", 0),
            ("Largest possible $M$", 1),
        ]:
            vals = [share(t, i) for t in group]
            z.append(
                " & ".join(
                    [
                        MARKETS[code] if i == 2 else "",
                        desc,
                        pct(min(vals)),
                        pct(median(vals)),
                        pct(max(vals)),
                    ]
                )
                + r"\\"
            )
    z.append("}")
    z.extend(policy_table(records))
    z.extend(comparison())
    return "\n".join(z) + "\n"


def graphic(records):
    lines = [
        r"\begin{tikzpicture}[x=0.116cm,y=0.068cm,font=\small]",
        r"\draw[thin] (0,0) -- (0,100);",
        r"\draw[densely dotted] (51.5,0) -- (51.5,100);",
    ]
    for a in (0, 20, 40, 60, 80, 100):
        lines.append(r"\draw[black!22,thin] (0,%d) -- (100,%d);" % (a, a))
        lines.append(r"\node[left] at (0,%d) {%d\%%};" % (a, a))
    for code, style in zip(CORE, ["solid", "dash pattern=on 2.5pt off 1.6pt"]):
        group = grouped(records, code=code)
        for i in (1, 2):
            xy = " ".join(
                "(%d,%.4f)" % (j, 100 * float(share(t, i))) for j, t in enumerate(group)
            )
            lines.append(
                r"\draw[black,line width=0.68pt,%s] plot coordinates {%s};" % (style, xy)
            )
    for a, b in [(25.5, "2025"), (76, "2026 to 8 December")]:
        lines.append(r"\node[below] at (%.1f,0) {%s};" % (a, b))
    lines.extend(
        [
            r"\node[right,font=\footnotesize,align=left] at (101,63) {Missed\\share floor};",
            r"\node[right,font=\footnotesize,align=left] at (101,21) {Largest\\holder\\ceiling};",
            r"\end{tikzpicture}",
        ]
    )
    return "\n".join(lines) + "\n"


def summaries(records):
    complete = [t for t in records if t.full]
    core = [t for t in records if t.code in CORE and t.date[:4] == "2025"]
    assert (
        len(records) == 909
        and len(complete) == 422
        and len(core) == 104
        and all(t.full for t in core)
    )
    assert all(t.bounds()[2] * 2 > t.z for t in core)
    for name, group in [
        ("All", records),
        ("Complete", complete),
        ("Suppressed", [t for t in records if not t.full]),
        ("Main", core),
    ]:
        vals = [metrics(t) for t in group]
        print(
            name,
            len(group),
            "majority missed",
            sum(2 * v[2] > t.z for v, t in zip(vals, group)),
            "median missed floor %",
            pct(median(share(t, 2) for t in group)),
            "wide majority",
            sum(2 * Panel(t.r, width=2).bounds()[2] > t.z for t in group),
        )
        print(
            "  stronger block floor",
            sum(v[0] > v[3] for v in vals),
            "above within-screen cap",
            sum(v[1] > v[5] for v in vals),
        )
    for code in CORE:
        group = grouped(core, code=code)
        print(
            code,
            "median gross-only ceiling %",
            pct(median(share(t, 4) for t in group)),
            "at least 25% feasible",
            sum(4 * t.bounds()[1] >= t.z for t in group),
        )
        print("  final row", group[-1].date, "Z", group[-1].z, "bounds", *group[-1].bounds())
    first = grouped(core, code=CORE[0])[-1]
    assert first.bounds() == (22655, 240130, 399680)
    assert grouped(core, code=CORE[1])[-1].bounds() == (204928, 824368, 4310652)


def main():
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions")
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--write", action="store_true", help="regenerate tables, chart and weekly values"
    )
    args = ap.parse_args()
    blob = (HERE / "observations.csv").read_bytes().replace(b"\r\n", b"\n")
    assert digest(blob) == INPUT_SHA
    vals = list(csv.reader(io.StringIO(blob.decode("utf-8"))))
    observations = [Panel(z) for z in vals[1:]]
    assert all(len(row) == 42 for row in vals)
    dates = sorted(set(t.date for t in observations))
    assert len(dates) == 101 and dates[0] == "2025-01-07" and dates[-1] == "2026-12-08"
    assert Counter((r.date, r.code) for r in observations) == Counter(
        (d, c) for d in dates for c in MARKETS
    )
    print("Public TFF extract SHA256", digest(blob))
    print("Small-book tests, one and two classes", *tail_tests())
    print("Small-book rank tests", ranks())
    print("Policy enumeration and cross-side tests", *checks())
    outputs = [
        ("weekly.csv", weekly(observations)),
        ("tables.tex", tables(observations)),
        ("figure.tex", graphic(observations)),
    ]
    for name, content in outputs:
        path = HERE / name
        if args.write:
            path.write_bytes(content.encode("utf-8"))
        assert path.read_text(encoding="utf-8") == content
        print(name, digest(content.encode("utf-8")))
    summaries(observations)
    policy_stats(observations)
    print("All checks passed.")


if __name__ == "__main__":
    main()
