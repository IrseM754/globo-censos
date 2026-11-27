"""San Marino resident population by citizenship (Ufficio Nazionale di Statistica, register) -> common format.

File: see data/raw/san_marino/statistica_cittadinanza/SOURCE.md (workbook "Popolazione presente per cittadinanza").

The workbook has one sheet: yearly columns (2016-) followed by the months of the last two years, and row blocks
"Popolazione con Residenza anagrafica" (Sammarinesi, Italiani, Altri, Totale; each by M, F, Totale) and
"Popolazione Soggiornante" (stay-permit holders, not residents) and "Popolazione presente" (both). Only the
resident population is used: it is the register population of the country, like the other population registers
on the map; the stay-permit holders are left out (they are not residents).

Mode (rule 3: categories as published, gaps never estimated):
  - culture/citizenship_country   Sammarinesi, Italiani, Altri (the three published groups), whole country as one
                                  unit (QUESTIONS.md Q40 = A), latest monthly column.
The latest monthly column is used, not the latest yearly one (newest official figure, QUESTIONS.md Q58; the yearly
columns are the December figures). The tooltip text of the source (sourcekind.san_marino/statistica_cittadinanza in
web/src/i18n/en.json) names the month; EXPECTED_MONTH makes the transform stop when a newer month is downloaded, so
that text is updated with it (same pattern as Denmark's EXPECTED_QUARTER).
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
MONTHS = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]
EXPECTED_MONTH = (2026, 9)   # = "Sep {year}" in sourcekind.san_marino/statistica_cittadinanza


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


def latest_month(cells: dict[int, dict[int, object]]) -> tuple[int, int, int]:
    """(column, year, month 1-12) of the last monthly column."""
    rows = sorted(cells)
    month_row = next(r for r in rows if "Dic" in cells[r].values())
    year_row = month_row - 1
    col = max(c for c, v in cells[month_row].items() if v in MONTHS)
    year_cols = [c for c, v in cells[year_row].items() if isinstance(v, float) and c <= col]
    if not year_cols:
        raise ValueError("no year above the monthly columns")
    return col, int(cells[year_row][max(year_cols)]), MONTHS.index(cells[month_row][col]) + 1


def resident_totals(cells: dict[int, dict[int, object]], col: int) -> dict[str, float]:
    """{group or "Totale": both-sexes total} of the resident block in column `col`."""
    rows = sorted(cells)
    labels_a = sorted((r, cells[r][1]) for r in rows if isinstance(cells[r].get(1), str))
    start = next(r for r, v in labels_a if v == RESIDENT_BLOCK)
    end = min([r for r, _ in labels_a if r > start] + [max(rows) + 1])
    out, group = {}, None
    for r in range(start, end):
        row = cells.get(r, {})
        if isinstance(row.get(2), str):
            group = row[2]
        if row.get(3) == TOTAL:
            out[group] = row.get(col)
    return out


def transform() -> tuple[pd.DataFrame, int]:
    cells = read_sheet(RAW)
    col, year, month = latest_month(cells)
    if (year, month) != EXPECTED_MONTH:
        raise ValueError(f"latest month {year}-{month:02d}: update EXPECTED_MONTH and "
                         "sourcekind.san_marino/statistica_cittadinanza")
    values = resident_totals(cells, col)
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
