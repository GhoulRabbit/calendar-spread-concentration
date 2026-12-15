"""Descriptive comparison years. Run directly only to re-extract public inputs."""

import argparse
import csv
import io
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
from books import Release
from joint import policy_cap
from source import CORE, HERE, MARKETS, digest, extract, read_archive

ARCHIVES = {
    2020: "c90d98d94db708772d669f263fb8061c75f8a7f681ba231fb21247e5c9798e6b",
    2021: "5c929991038c70ae2501661b6d442b9e784d3c29d3166ceac2e21b45ac93d56a",
    2022: "94c9c1fdee9dfbe377a09923ddfe26b88d3460605dd076081f221ad367d88601",
    2023: "43c3dbdd4d01fceefad5e457003751cdc0974c7cf46097b322e26e9e2fe44d7a",
    2024: "3f00585741a7cf76c207df640951d644dd91ff22a1106b38ca37a2469c765637",
}
FILE = HERE / "earlier.csv"


def comparison():
    snapshot = FILE.read_bytes().replace(b"\r\n", b"\n")
    rows = list(csv.reader(io.StringIO(snapshot.decode())))[1:]
    assert digest(snapshot) == "b120daf57a9060d5c9ead7106300d7601a2d127af22b1bfa92464779128b2d4a"
    assert len(rows) == 2349
    dates = set(r[0] for r in rows)
    assert Counter((r[0], r[1]) for r in rows) == Counter((d, c) for d in dates for c in MARKETS)
    counts = {y: [0, 0, 0, 0, 0] for y in ARCHIVES}
    for row in rows:
        r = Release(row)
        assert all(sum(int(a) for a in row[20+j:32:3] if a != ".") >= 8 for j in (0, 1))
        d = counts[int(row[0][:4])]
        d[0] += 1
        d[1] += int(4 * policy_cap(r) < r.z)
        d[2] += int(2 * r.bounds()[2] > r.z)
        if r.code in CORE:
            d[3] += 1
            d[4] += int(2 * r.bounds()[2] > r.z)
    print("Earlier extract SHA256", digest(snapshot))
    print("Year, rows, assignment cap below 25%, elementary majority, core rows, core majority")
    results = [r"\newcommand{\EarlierRows}{%"]
    for year, record in counts.items():
        print(year, *record)
        results.append(" & ".join(map(str, [year, *record])) + r"\\")
    results.append("}")
    assert sum(r[1] for r in counts.values()) == 2338
    return results


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--local", type=Path)
    args.add_argument("--write", action="store_true")
    opt = args.parse_args()
    data = []
    for year, pinned in ARCHIVES.items():
        archive = read_archive(year, opt.local)
        print(year, digest(archive), "match" if digest(archive) == pinned else "archive differs")
        data.append((year, archive))
    rows = extract(data)
    if opt.write:
        FILE.write_bytes(rows)
    if FILE.read_bytes().replace(b"\r\n", b"\n") != rows:
        raise SystemExit("At least one selected field has changed")
    print("Selected observations agree with annual archives.")
    comparison()
