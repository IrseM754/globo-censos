"""KSH 2011 census, demographic tables 1.1.9 and 2.1.18 (download_ksh_hungary_birthplace_timeline.py) -> common
format: country of birth of Hungary at the censuses of 2001 and 2011, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/magyarorszag/ksh_census2011_birthplace_timeline/{04_01_01_09.xls, 04_02_01_18.xls}
Writes  <out-dir>/magyarorszag_ksh_census2011_birthplace_timeline.csv and the .labels_en.json sidecar

Country only (NUTS0 HU); every other region stays 'no data'.
  2001  table 1.1.9, block "2001", number column "Összesen": "Magyarországon született" (born in Hungary) and
        "Külföldön született" (born abroad); the census tables of that year give no country here.
  2011  table 2.1.18, block "Összesen" (both sexes), column "Összesen" (all citizenships): "Magyarország", the
        rows under "Külföld" (7 countries, "Egyéb európai ország", 4 continents) and "Ismeretlen" (unknown).
        "Külföld együtt" (abroad, subtotal: checked against its rows) and "Ebből: EU-tagország" (of which EU member
        states, overlapping) are not categories. The 2011 total and the born-in-Hungary / abroad / unknown figures
        are also checked against the block "2011" of table 1.1.9.
Each partition must add up exactly to the published total. `category` = the Hungarian label as published. KSH
publishes no English edition of these two tables: English labels are the plain translations in ENGLISH.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "magyarorszag/ksh_census2011_birthplace_timeline"
STEM = "magyarorszag_ksh_census2011_birthplace_timeline"
RAW = schema.RAW_DIR / "magyarorszag" / "ksh_census2011_birthplace_timeline"
BV = "NUTS2024"
TOTAL = "Összesen"
ABROAD_HEADER, ABROAD_TOTAL, OF_WHICH = "Külföld", "Külföld együtt", "Ebből: EU-tagország"
HOME, UNKNOWN = "Magyarország", "Ismeretlen"
ENGLISH = {
    "Magyarországon született": "Born in Hungary", "Külföldön született": "Born abroad",
    "Ismeretlen helyen született": "Born at an unknown place",
    "Magyarország": "Hungary", "Ausztria": "Austria", "Horvátország": "Croatia", "Szerbia": "Serbia",
    "Románia": "Romania", "Szlovákia": "Slovakia", "Szlovénia": "Slovenia", "Ukrajna": "Ukraine",
    "Egyéb európai ország": "Other European country", "Ázsia": "Asia", "Afrika": "Africa", "Amerika": "America",
    "Ausztrália és Óceánia": "Australia and Oceania", "Ismeretlen": "Unknown",
}


def count(cell) -> int:
    if isinstance(cell, str) and cell.strip() in ("–", "-"):
        return 0
    if isinstance(cell, float) and cell == int(cell) and cell >= 0:
        return int(cell)
    raise ValueError(f"not a count: {cell!r}")


def by_place() -> dict[int, tuple[int, dict[str, int]]]:
    """{census year: (total, {row label: count})} from table 1.1.9 (number column "Összesen")."""
    sh = xlrd.open_workbook(RAW / "04_01_01_09.xls").sheet_by_index(0)
    head = [str(v).strip() for v in sh.row_values(1)]
    col = head.index(TOTAL)                       # the first "Összesen": numbers (the second one: percentages)
    out: dict[int, tuple[int, dict[str, int]]] = {}
    year, rows = None, {}
    for r in range(2, sh.nrows):
        label = sh.cell_value(r, 0)
        if isinstance(label, float):
            year, rows = int(label), {}
        elif str(label).strip() == TOTAL:
            out[year] = (count(sh.cell_value(r, col)), rows)
        elif str(label).strip() and year is not None and sh.cell_value(r, col) != "":
            rows[str(label).strip()] = count(sh.cell_value(r, col))
    return out


def by_country() -> tuple[int, dict[str, int]]:
    """(total, {country or continent of birth: count}) from the block of both sexes of table 2.1.18."""
    sh = xlrd.open_workbook(RAW / "04_02_01_18.xls").sheet_by_index(0)
    head = [str(v).strip() for v in sh.row_values(1)]
    col = len(head) - 1
    if head[col] != TOTAL:
        raise ValueError(f"table 2.1.18: last column is {head[col]!r}")
    labels = [str(sh.cell_value(r, 0)).strip() for r in range(sh.nrows)]
    start = max(r for r, v in enumerate(labels) if v == TOTAL and sh.cell_value(r, col) == "")   # block header
    rows, abroad, total = {}, None, None
    for r in range(start + 1, sh.nrows):
        label = labels[r]
        if label in ("", ABROAD_HEADER, OF_WHICH):
            continue
        value = count(sh.cell_value(r, col))
        if label == ABROAD_TOTAL:
            abroad = value
        elif label == TOTAL:
            total = value
        elif label in rows:
            raise ValueError(f"table 2.1.18: row {label!r} twice")
        else:
            rows[label] = value
    if total is None or abroad != sum(v for k, v in rows.items() if k not in (HOME, UNKNOWN)):
        raise ValueError("table 2.1.18: the rows under 'Külföld' do not add up to 'Külföld együtt'")
    return total, rows


def transform() -> tuple[pd.DataFrame, dict]:
    parts = tl.Partitions(SOURCE_ID)
    place = by_place()
    total01, rows01 = place[2001]
    parts.add("HU", "NUTS0", BV, 2001, "culture", "country_of_birth", total01, rows01, where="1.1.9, 2001")
    total11, rows11 = by_country()
    check_total, check = place[2011]
    abroad = sum(v for k, v in rows11.items() if k not in (HOME, UNKNOWN))
    if (total11, rows11[HOME], abroad, rows11[UNKNOWN]) != (
            check_total, check["Magyarországon született"], check["Külföldön született"],
            check["Ismeretlen helyen született"]):
        raise ValueError("2011: table 2.1.18 differs from table 1.1.9")
    parts.add("HU", "NUTS0", BV, 2011, "culture", "country_of_birth", total11, rows11, where="2.1.18")
    df = parts.frame()
    cats = sorted(set(df.loc[df["category"] != schema.NO_DATA_CATEGORY, "category"]))
    print({2001: total01, 2011: total11}, len(cats), "categories")
    return df, {"country_of_birth": {c: ENGLISH[c] for c in cats}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
