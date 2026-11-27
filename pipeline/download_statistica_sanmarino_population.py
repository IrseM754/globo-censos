r"""Download the resident population of San Marino (civil register, latest month) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. San Marino
is outside NUTS and drawn as one unit (QUESTIONS.md Q40 = A); the Ufficio Nazionale di Statistica publishes the
register population every month in the workbook "Popolazione presente per cittadinanza" (the same workbook the
citizenship mode reads, see download_statistica_sanmarino.py).

The population is the "Totale" (all citizenships, both sexes) of the block "Popolazione con Residenza anagrafica"
(residents in the civil register; stay-permit holders are not residents and are left out, as in the citizenship
mode), in the **latest monthly column** (newest figure, Q58). Checked: it equals the sum of the three citizenship
groups' totals of the same column.

openpyxl cannot open the workbook (malformed date in docProps/core.xml): the sheet XML is read with
transform_statistica_sanmarino.read_sheet.

Licence: printed in the workbook (use and publication allowed citing the source) -> the workbook is versioned.

Writes:
  data/raw/san_marino/statistica_population/popolazione_presente_per_cittadinanza.xlsx + SOURCE.md
  data/processed/population/san_marino_statistica_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_statistica_sanmarino_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_statistica_sanmarino import FILE_NAME, PAGE, find_link, get  # noqa: E402
from transform_boundaries_sanmarino_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402
from transform_statistica_sanmarino import GROUPS, RESIDENT_BLOCK, TOTAL, read_sheet  # noqa: E402

SOURCE_ID = "san_marino/statistica_population"
RAW = schema.RAW_DIR / "san_marino" / "statistica_population"
OUT = schema.PROCESSED_DIR / "population" / "san_marino_statistica_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
MONTHS = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December"]

SOURCE_MD = """# Ufficio Nazionale di Statistica (San Marino) — resident population, {month_en} {year}

- **Publisher**: Ufficio Nazionale di Statistica della Repubblica di San Marino (Ufficio Informatica, Tecnologia,
  Dati e Statistica).
- **Page**: {page} ("Dati statistici -> Popolazione -> Struttura demografica").
- **File**: `{name}` — {url} ({size} bytes, SHA-256 {sha})
- **Reference date**: {month_en} {year} (latest monthly column of the workbook "Popolazione presente per
  cittadinanza"; register population of the month).
- **Download date**: {date}
- **Licence**: as printed in the workbook: "I dati elaborati sono patrimonio della collettività: è consentito il
  loro utilizzo e la loro pubblicazione con la citazione della fonte" (use and publication allowed, citing the
  source). File versioned. Cited as "Ufficio Nazionale di Statistica della Repubblica di San Marino".
- **Variable**: "Popolazione con Residenza anagrafica", Totale (all citizenships, both sexes) = {total} persons;
  stay-permit holders ("Popolazione Soggiornante") are not residents and are not counted. Checked: equals the sum of
  the Sammarinesi, Italiani and Altri totals. Shown as the total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the whole country as one unit (SMADM2017 `SM`, QUESTIONS.md Q40 = A).
- **Reproduce**: `pipeline/download_statistica_sanmarino_population.py` →
  `data/processed/population/san_marino_statistica_population.csv`.
"""


def latest_month(cells: dict[int, dict[int, object]]) -> tuple[int, int, int]:
    """(column, year, month 1-12) of the last monthly column."""
    rows = sorted(cells)
    month_row = next(r for r in rows if "Dic" in cells[r].values())
    year_row = month_row - 1
    col = max(c for c, v in cells[month_row].items() if v in MONTHS)
    year_cols = [c for c, v in cells[year_row].items() if isinstance(v, float) and c <= col]
    if not year_cols:
        raise SystemExit("no year above the monthly columns")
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


def parse(cells: dict[int, dict[int, object]]) -> tuple[pd.DataFrame, int]:
    col, year, month = latest_month(cells)
    values = resident_totals(cells, col)
    if set(values) != {*GROUPS, TOTAL} or any(not isinstance(v, float) for v in values.values()):
        raise SystemExit(f"unexpected resident block: {values}")
    total = values.pop(TOTAL)
    if sum(values.values()) != total:
        raise SystemExit(f"groups add up to {sum(values.values())}, published total {total}")
    df = pd.DataFrame([{"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": year,
                        "population": int(total), "source_id": SOURCE_ID}])
    return df[POP_COLUMNS], month


def download() -> Path:
    url = find_link(get(PAGE).decode("utf-8", "replace"))
    content = get(url)
    if not content.startswith(b"PK"):
        raise SystemExit(f"{url} is not an xlsx file")
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / FILE_NAME
    path.write_bytes(content)
    df, month = parse(read_sheet(path))
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        month_en=MONTHS_EN[month - 1], year=int(df["year"].iloc[0]), page=PAGE, name=FILE_NAME, url=url,
        size=len(content), sha=hashlib.sha256(content).hexdigest(), date=dt.date.today().isoformat(),
        total=int(df["population"].iloc[0])), encoding="utf-8")
    return path


def main(argv: list[str]) -> int:
    path = RAW / FILE_NAME
    if "--offline" in argv:
        if not path.exists():
            print(f"Missing {path}; run without --offline")
            return 1
    else:
        path = download()
    df, month = parse(read_sheet(path))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: San Marino {MONTHS_EN[month - 1]} {df['year'].iloc[0]}, "
          f"{df['population'].iloc[0]} residents")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
