"""North Macedonia, census of 1994, ethnicity (SSO Statistical Yearbook 2014, table T-03.01.3) -> common format:
the figure North Macedonia shows at the first position of the timeline (year 2000; QUESTIONS.md Q125, Q130.7).

Reads   data/raw/severna_makedonija/makstat_census1994_timeline/godisnik2014_T-03.01.3.txt
        (download_makstat_north_macedonia_census1994_timeline.py: pdftotext -table of the yearbook page)
Writes  data/processed/severna_makedonija_makstat_census1994_timeline.csv and the .labels_en.json sidecar

Table "T-03.01.3: Population according to declared ethnic affiliation, by censuses": one row per ethnic affiliation,
columns = the censuses of 1953, 1961, 1971, 1981, 1991, 1994 and 2002 (national totals). The column 1994 ->
culture/ethnicity for the country (MK, NUTS 0) and its single NUTS 2 region MK00 (same territory), as the Republic
rows of the 2002 census source. No settlement or municipality is summed: the national figures are published.

Reading the page text: numbers use a space as thousands separator and the cells of a row are separated by two or
more spaces; the two rows whose cells are not separated that way (the total and "Македонци") are read with the
only split of their digit groups into seven numbers (a group of fewer than three digits always starts a number).
"-" = none, "..." = not available, a trailing "*" is a footnote mark.
Checks: the columns 1971, 1981, 1994 and 2002 must each add up exactly to the published total row (as printed, the
columns 1961 and 1991 do not: 3 and 20 persons more than their totals, 1991 with a footnoted cell; they are not
used); the 2002 column is also compared in the tests with the 2002 census source of the project.

`category` = the Macedonian name as published (wrapped labels joined); English label = the English name printed on
the same row of the yearbook.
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

SOURCE_ID = "severna_makedonija/makstat_census1994_timeline"
STEM = "severna_makedonija_makstat_census1994_timeline"
RAW = schema.RAW_DIR / "severna_makedonija" / "makstat_census1994_timeline" / "godisnik2014_T-03.01.3.txt"
YEAR = 1994
LAYER, VARIABLE = "culture", "ethnicity"
REGIONS = {"MK": "NUTS0", "MK00": "NUTS2"}
CENSUSES = [1953, 1961, 1971, 1981, 1991, 1994, 2002]
CHECKED = [1971, 1981, 1994, 2002]              # columns that add up as printed (see the docstring)
TOTAL_ROW, TOTAL_EN, END = "ВКУПНО", "TOTAL", "1) "
CELL = re.compile(r"\d{1,3}(?: \d{3})*\*?|-|\.\.\.")


def have_raw() -> bool:
    return RAW.is_file()


def number(cell: str) -> int | None:
    if cell == "...":
        return None
    return 0 if cell == "-" else int(cell.rstrip("*").replace(" ", ""))


def cells_of(body: str) -> list[int | None]:
    """The seven census cells of a row (text between the Macedonian and the English label)."""
    cells = re.split(r"\s{2,}", body.strip())
    if len(cells) == len(CENSUSES) and all(CELL.fullmatch(c) for c in cells):
        return [number(c) for c in cells]
    groups = body.split()
    if not all(re.fullmatch(r"\d{1,3}", g) for g in groups):
        raise ValueError(f"unexpected cells: {body!r}")
    starts = [i for i, g in enumerate(groups) if len(g) < 3 or i == 0]
    if len(starts) != len(CENSUSES) or any(g.startswith("0") for g in (groups[i] for i in starts)):
        raise ValueError(f"no single way to read seven numbers in {body!r}")
    return [int("".join(groups[a:b])) for a, b in zip(starts, starts[1:] + [len(groups)])]


def read() -> tuple[dict[str, dict[int, int | None]], dict[str, str]]:
    """({Macedonian label: {census: count}} with the total row, {Macedonian label: English label})."""
    lines = RAW.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(TOTAL_ROW))
    end = next(i for i, line in enumerate(lines) if i > start and line.startswith(END))
    rows: list[list] = []            # [label, cells, English]
    for line in lines[start:end]:
        if not line.strip():
            continue
        m = re.match(r"^(?P<label>\S(?:.*?\S)?)\s{2,}(?P<body>[\d\-.].*?)\s{2,}(?P<en>[A-Za-z][A-Za-z ]*)$", line)
        if m:
            rows.append([m["label"], cells_of(m["body"]), m["en"].strip()])
            continue
        m = re.match(r"^(?P<label>\S(?:.*?\S)?)?\s*(?P<en>(?<=\s{2})[A-Za-z][A-Za-z ]*)?$", line)
        if not m or not rows or re.search(r"\d", line):
            raise ValueError(f"unexpected line: {line!r}")
        if m["label"]:                # wrapped labels continue the previous row
            rows[-1][0] += " " + m["label"]
        if m["en"]:
            rows[-1][2] += " " + m["en"].strip()
    table = {label: dict(zip(CENSUSES, cells)) for label, cells, _ in rows}
    if len(table) != len(rows):
        raise ValueError("row twice")
    return table, {label: en for label, _, en in rows}


def transform() -> tuple[pd.DataFrame, dict]:
    table, english = read()
    if english[TOTAL_ROW] != TOTAL_EN:
        raise ValueError("total row not found")
    total = table.pop(TOTAL_ROW)
    for census in CHECKED:
        column = [cells[census] for cells in table.values()]
        if None in column or sum(column) != total[census]:
            raise ValueError(f"census {census}: rows do not add up to the published total {total[census]}")
    values = {label: cells[YEAR] for label, cells in table.items()}
    parts = tl.Partitions(SOURCE_ID)
    for rid, level in REGIONS.items():
        parts.add(rid, level, "NUTS2024", YEAR, LAYER, VARIABLE, total[YEAR], values, where="yearbook 2014 T-03.01.3")
    return parts.frame(), {VARIABLE: {c: english[c] for c, v in values.items() if v}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["region_id"] == "MK")]
    print(d.assign(en=d["category"].map(labels[VARIABLE]))[["category", "en", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
