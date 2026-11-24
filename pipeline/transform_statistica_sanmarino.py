"""San Marino resident population by citizenship (Ufficio Nazionale di Statistica, register) -> common format.

File: see data/raw/san_marino/statistica_cittadinanza/SOURCE.md (workbook "Popolazione presente per cittadinanza").

The workbook has one sheet: yearly columns (2016-) followed by the months of the last two years, and row blocks
"Popolazione con Residenza anagrafica" (Sammarinesi, Italiani, Altri, Totale; each by M, F, Totale) and
"Popolazione Soggiornante" (stay-permit holders, not residents) and "Popolazione presente" (both). Only the
resident population is used: it is the register population of the country, like the other population registers
on the map; the stay-permit holders are left out (they are not residents).

Mode (rule 3: categories as published, gaps never estimated):
  - culture/citizenship_country   Sammarinesi, Italiani, Altri (the three published groups), whole country as one
                                  unit (QUESTIONS.md Q40 = A), latest yearly column.
The yearly column is used, not the latest month: the yearly figures are the December figures (checked against the
December column when the monthly series has it), so the reference date is the end of the year, which the map can
show with the year alone ("population register, Dec {year}").
The three groups must add up to the published resident total (checked). The variable name is shared with the
Eurostat census hub, so build_dev_geojson.py gives it the "__national" suffix (own mode).

openpyxl cannot open the workbook (malformed date in docProps/core.xml), so the sheet XML is read directly.

Writes data/processed/san_marino_statistica_register.csv.
"""
from __future__ import annotations

import html
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_sanmarino_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

RAW = schema.RAW_DIR / "san_marino" / "statistica_cittadinanza" / "popolazione_presente_per_cittadinanza.xlsx"
OUT = schema.PROCESSED_DIR / "san_marino_statistica_register.csv"
SOURCE_ID = "san_marino/statistica_cittadinanza"
LAYER, VARIABLE = "culture", "citizenship_country"
RESIDENT_BLOCK = "Popolazione con Residenza anagrafica"
GROUPS = ["Sammarinesi", "Italiani", "Altri"]
TOTAL = "Totale"
DECEMBER = "Dic"


def clean(s: str) -> str:
    return " ".join(html.unescape(s).replace("\xa0", " ").split())


def col_index(letters: str) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def read_sheet(path: Path) -> dict[int, dict[int, object]]:
    """{row: {column: value}} of the first sheet; shared strings resolved and cleaned, numbers as float."""
    z = zipfile.ZipFile(path)
    sst = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
    strings = [clean("".join(re.findall(r"<t[^>]*>([^<]*)</t>", si))) for si in re.findall(r"<si>(.*?)</si>", sst, re.S)]
    sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    cells: dict[int, dict[int, object]] = {}
    for m in re.finditer(r'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', sheet, re.S):
        letters, row, attrs, body = m.groups()
        v = re.search(r"<v>(.*?)</v>", body or "")
        if not v:
            continue
        val: object = strings[int(v.group(1))] if 't="s"' in attrs else float(v.group(1))
        if val == "":
            continue
        cells.setdefault(int(row), {})[col_index(letters)] = val
    return cells


def transform() -> tuple[pd.DataFrame, int]:
    cells = read_sheet(RAW)
    # Header rows: the first row with years (yearly columns), the next ones with the year and month of the monthly columns.
    rows = sorted(cells)
    year_row = next(r for r in rows if sum(isinstance(v, float) and 2000 < v < 2100 for v in cells[r].values()) >= 3)
    years = {c: int(v) for c, v in cells[year_row].items() if isinstance(v, float)}
    month_row = next(r for r in rows if r > year_row and DECEMBER in cells[r].values())
    month_year_row = month_row - 1
    first_month_col = min(c for c, v in cells[month_row].items() if isinstance(v, str))
    yearly = {c: y for c, y in years.items() if c < first_month_col}
    col = max(yearly, key=lambda c: (yearly[c], -c))
    year = yearly[col]
    # December column of that year in the monthly series, when present.
    dec_col, current_year = None, None
    for c in sorted(cells[month_row]):
        if isinstance(cells[month_year_row].get(c), float):
            current_year = int(cells[month_year_row][c])
        if cells[month_row][c] == DECEMBER and current_year == year:
            dec_col = c

    # Resident block: from its label row to the next block label (column A).
    labels_a = sorted((r, cells[r][1]) for r in rows if isinstance(cells[r].get(1), str) and r > month_row)
    start = next(r for r, v in labels_a if v == RESIDENT_BLOCK)
    end = min([r for r, _ in labels_a if r > start] + [max(rows) + 1])
    values, group = {}, None
    for r in range(start, end):
        row = cells.get(r, {})
        if isinstance(row.get(2), str):
            group = row[2]
        if row.get(3) == TOTAL:
            values[group] = row.get(col)
            if dec_col is not None and row.get(dec_col) != row.get(col):
                raise ValueError(f"{group}: yearly {year} figure {row.get(col)} differs from December {row.get(dec_col)}")
    if set(values) != {*GROUPS, TOTAL} or any(not isinstance(v, float) for v in values.values()):
        raise ValueError(f"unexpected resident block: {values}")
    total = values.pop(TOTAL)
    if sum(values.values()) != total:
        raise ValueError(f"groups add up to {sum(values.values())}, published total {total}")
    df = pd.DataFrame([dict(region_id=REGION_ID, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=year,
                            layer=LAYER, variable=VARIABLE, category=g, value=values[g], share=values[g] / total,
                            source_id=SOURCE_ID) for g in GROUPS if values[g] > 0], columns=schema.COLUMNS)
    return schema.coerce(df), year


def main() -> int:
    if not RAW.is_file():
        print(f"Missing {RAW}; run pipeline/download_statistica_sanmarino.py first")
        return 1
    df, year = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"San Marino {year}: {dict(zip(df['category'], df['value']))}")
    print(f"Saved: {OUT} ({len(df)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
