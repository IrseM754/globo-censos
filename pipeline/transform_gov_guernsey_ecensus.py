"""Guernsey Electronic Census (States of Guernsey): population by country of birth -> common format.

File: see data/raw/guernsey/ecensus/SOURCE.md (supplementary spreadsheet of the quarterly bulletin, not versioned).

Mode (rule 3: categories as published, nothing estimated):
  - culture/country_of_birth   sheet "Country of Birth", latest snapshot column ("Count_31.03.YY"): the countries and
                               areas exactly as published (e.g. "England", "United Kingdom (not specified)",
                               "Other Europe") and "Country of birth unknown" (a published category: its share is
                               large because the records do not always hold the place of birth)

The figures cover "Guernsey" = the islands of Guernsey, Herm, Jethou and Lihou (QUESTIONS.md Q45 = A: one unit);
Alderney and Sark are not in them and get the category "no data". The "Geographic_Area_Of_Birth" column (Crown
Dependencies, Europe, Rest of World, UK and ROI) is a grouping of the rows and is not used. The rows must add up to
the published TOTAL. These are first estimates (the sheet says they are not revised). Labels are already English.

Writes data/processed/guernsey_ecensus_register.csv.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_guernsey_islands import ALDERNEY, BOUNDARY_VERSION, GUERNSEY, LEVEL, SARK  # noqa: E402

RAW = schema.RAW_DIR / "guernsey" / "ecensus" / "guernsey_ecensus_supplementary.xlsx"
OUT = schema.PROCESSED_DIR / "guernsey_ecensus_register.csv"
SOURCE_ID = "guernsey/ecensus"
SHEET = "Country of Birth"
LAYER, VARIABLE = "culture", "country_of_birth"
COUNT = re.compile(r"Count_31\.03\.(\d{2})")


def read(path: Path = RAW) -> tuple[int, dict[str, int], int]:
    ws = openpyxl.load_workbook(path, data_only=True, read_only=True)[SHEET]
    rows = [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]
    h = next(i for i, r in enumerate(rows) if r[1] == "Country_Of_Birth")
    header = rows[h]
    years = {j: 2000 + int(m.group(1)) for j, c in enumerate(header) if (m := COUNT.fullmatch(str(c or "")))}
    if not years:
        raise ValueError(f"no Count_31.03.YY columns in {header}")
    col = max(years, key=years.get)
    out, total = {}, None
    for r in rows[h + 1:]:
        name = str(r[1]).strip()
        if name == "TOTAL":
            total = int(r[col])
            break
        if name in out:
            raise ValueError(f"repeated row {name!r}")
        out[name] = int(r[col])
    if total is None or sum(out.values()) != total:
        raise ValueError(f"rows add up to {sum(out.values())}, TOTAL is {total}")
    return years[col], out, total


def transform(path: Path = RAW) -> pd.DataFrame:
    year, cats, total = read(path)
    rows = [dict(region_id=GUERNSEY, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=year, layer=LAYER,
                 variable=VARIABLE, category=c, value=v, share=v / total, source_id=SOURCE_ID)
            for c, v in cats.items() if v > 0]
    for rid in (ALDERNEY, SARK):
        rows.append(dict(region_id=rid, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=year, layer=LAYER,
                         variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                         source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    if not RAW.is_file():
        print(f"Missing {RAW}; run pipeline/download_gov_guernsey_ecensus.py first")
        return 1
    df = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    g = df[df["region_id"] == GUERNSEY]
    print(f"Guernsey 31 March {g['year'].iloc[0]}: {len(g)} categories, total {int(g['value'].sum())}")
    print(f"Saved: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
