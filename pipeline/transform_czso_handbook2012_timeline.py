"""ČSÚ Demographic Handbook 2012, table 1-17 (download_czso_handbook2012_timeline.py) -> common format: mother
tongue of the Czech Republic at the census of 2001, for the timeline (QUESTIONS.md Q84). The 2011 block is not
written: the 2011 mother tongue comes, with more languages and by kraj, from Tab. 614 of the census volumes
(transform_czso_census2011_timeline.py), whose national sums equal this table's 2011 figures.

Reads   data/raw/cesko/czso_handbook2012_timeline/4032130117.xls
Writes  <out-dir>/cesko_czso_handbook2012_timeline.csv and the .labels_en.json sidecar

The table has one block per census ("Rok 2001", "Rok 2011"): rows = mother tongue, columns = ethnicity; only the
first column ("celkem / Total") is used. Country only (NUTS0 CZ); every other region stays 'no data'.
A row whose total is "." is not published separately in that census (2001: Hungarian, Ruthenian, Ukrainian; they
are inside "Ostatní") and is skipped; the published rows must add up exactly to the row "Celkem".
`category` = the Czech row label as published, without the footnote mark ("Ostatní3)" -> "Ostatní"; in 2011 it
includes persons with two mother tongues). English labels: the table's own English column.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "cesko/czso_handbook2012_timeline"
STEM = "cesko_czso_handbook2012_timeline"
RAW = schema.RAW_DIR / "cesko" / "czso_handbook2012_timeline"
BV = "NUTS2024"
YEARS = (2001,)   # 2011: the full list by kraj comes from Tab. 614 (transform_czso_census2011_timeline.py)
TOTAL_ROW = "Celkem"
NOT_PUBLISHED = "."


def blocks() -> dict[int, list[tuple[str, object, str]]]:
    """{census year: [(Czech label, value of the column 'celkem', English label)]} for every block of the table."""
    x = pd.read_excel(RAW / "4032130117.xls", header=None)
    if str(x.iloc[4, 1]).strip() != "celkem" or str(x.iloc[5, 1]).strip() != "Total":
        raise ValueError("table 1-17: the first data column is not 'celkem / Total'")
    out: dict[int, list] = {}
    year = None
    for _, r in x.iloc[6:].iterrows():
        label = "" if pd.isna(r[0]) else str(r[0]).strip()
        m = re.fullmatch(r"Rok (\d{4})", label)
        if m:
            year = int(m.group(1))
            out[year] = []
        elif not label or pd.isna(r[1]):
            year = None if not label else year      # the footnotes follow an empty row
        elif year is not None:
            out[year].append((re.sub(r"\d\)$", "", label), r[1], str(r[x.shape[1] - 1]).strip()))
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    parts = tl.Partitions(SOURCE_ID)
    labels: dict[str, str] = {}
    table = blocks()
    for year in YEARS:
        rows = table[year]
        if rows[0][0] != TOTAL_ROW:
            raise ValueError(f"{year}: first row is {rows[0][0]!r}")
        values = {}
        for cz, value, en in rows[1:]:
            if isinstance(value, str) and value.strip() == NOT_PUBLISHED:
                continue
            values[cz] = int(value)
            if labels.setdefault(cz, en) != en:
                raise ValueError(f"{cz}: two English labels")
        parts.add("CZ", "NUTS0", BV, year, "language", "mother_tongue", int(rows[0][1]), values, where=str(year))
        print(year, int(rows[0][1]), len(values), "categories")
    return parts.frame(), {"mother_tongue": labels}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
