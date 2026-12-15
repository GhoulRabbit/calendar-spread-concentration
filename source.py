"""Extract the public CFTC TFF futures-only release. Python 3, standard library."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
URL = "https://www.cftc.gov/files/dea/history/fut_fin_txt_{}.zip"
MARKETS = {
    "042601": "Two-year note",
    "134741": "Three-month SOFR",
    "044601": "Five-year note",
    "043602": "Ten-year note",
    "043607": "Ultra ten-year",
    "020601": "Treasury bond",
    "020604": "Ultra bond",
    "045601": "Fed funds",
    "134742": "One-month SOFR",
}
CORE = tuple(MARKETS)[:2]
YEARS = (2025, 2026)
THROUGH = "2026-12-08"
COLUMNS = [2, 3, 7, *range(8, 24), *range(58, 81)]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(archives):
    records = []
    header = None
    for year, data in archives:
        with ZipFile(io.BytesIO(data)) as z, z.open("FinFutYY.txt") as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding="latin-1"))
            names = next(reader)
            selected = [names[i].strip() for i in COLUMNS]
            if header is None:
                header = selected
            assert header == selected
            for row in reader:
                code = row[3].strip()
                date = row[2].strip()
                if code not in MARKETS or date > THROUGH:
                    continue
                assert date.startswith(str(year) + "-")
                records.append([row[j].strip() for j in COLUMNS])
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(sorted(records))
    return buf.getvalue().encode("utf-8")


def read_archive(year, folder):
    if folder is not None:
        return (folder / f"{year}.zip").read_bytes()
    req = Request(URL.format(year), headers={"User-Agent": "Academic TFF data replication"})
    with urlopen(req, timeout=60) as f:
        return f.read()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--local", type=Path, help="folder with YEAR.zip, otherwise use CFTC")
    ap.add_argument(
        "--write", action="store_true", help="replace observations.csv with extract"
    )
    args = ap.parse_args()
    files = [(y, read_archive(y, args.local)) for y in YEARS]
    for y, b in files:
        print(y, digest(b))
    sample = extract(files)
    path = HERE / "observations.csv"
    print("Extract", digest(sample), sample.count(b"\n") - 1)
    if args.write:
        path.write_bytes(sample)
    else:
        if path.read_bytes().replace(b"\r\n", b"\n") != sample:
            raise SystemExit(
                "CFTC values or fields have changed. Inspect revisions separately."
            )
        print("Exact match to supplied observations.")
