r"""Total population of Montenegro (MONSTAT estimate, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Montenegro at 1 January 2025; MONSTAT publishes its estimate at 31 December 2025.

Source: MONSTAT workbook "Population estimates and main demographic indicators", sheet "Tab 2", downloaded by
pipeline/download_monstat_population.py (data/raw/crna_gora/monstat_population/, SOURCE.md; not versioned). The
newest "31. decembar <year>" column group is used, sub-column "Total", row "Ukupno / Total" (all ages).

Geography (NUTS 2024): Montenegro is one region at every level, so the published national total is written for
`ME` (NUTS 0), `ME00` (NUTS 2) and `ME000` (NUTS 3) — the same territory, nothing split. MONSTAT gives no
municipal population estimates in this release, and Montenegro has no LAU geometry in the map.

Writes:
  data/processed/population/crna_gora_monstat_population.csv   region_id, level, boundary_version, year,
                                                               population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_monstat_montenegro.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "crna_gora/monstat_population"
RAW = schema.RAW_DIR / "crna_gora" / "monstat_population" / "population-estimates-and-main-demographic-indicators.xlsx"
SHEET = "Tab 2"
OUT = schema.PROCESSED_DIR / "population" / "crna_gora_monstat_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
END_RE = re.compile(r"31\.\s*decembar\s+(\d{4})")
REGIONS = [("ME", "NUTS0"), ("ME00", "NUTS2"), ("ME000", "NUTS3")]


def read(path: Path = RAW) -> tuple[int, int]:
    """(year, total population of Montenegro at 31 December of the newest year in Tab 2)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = [list(r) for r in wb[SHEET].iter_rows(values_only=True)]
    header = next(i for i, r in enumerate(rows) if any(isinstance(c, str) and END_RE.search(c) for c in r))
    years = {j: int(END_RE.search(c).group(1)) for j, c in enumerate(rows[header])
             if isinstance(c, str) and END_RE.search(c)}
    col = max(years, key=years.get)
    if "Total" not in str(rows[header + 1][col] or ""):
        raise SystemExit(f"{SHEET}: column {col} is {rows[header + 1][col]!r}, expected the 'Total' sub-column")
    totals = [r[col] for r in rows[header + 2:] if r and isinstance(r[0], str) and r[0].startswith("Ukupno")]
    if len(totals) != 1:
        raise SystemExit(f"{SHEET}: expected one 'Ukupno' row, found {len(totals)}")
    return years[col], int(totals[0])


def build(year: int, total: int) -> pd.DataFrame:
    if total <= 0:
        raise SystemExit(f"implausible total {total}")
    return pd.DataFrame([{"region_id": rid, "level": level, "boundary_version": "NUTS2024", "year": year,
                          "population": total, "source_id": SOURCE_ID} for rid, level in REGIONS],
                        columns=POP_COLUMNS)


def main() -> int:
    year, total = read()
    out = build(year, total)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}; Montenegro {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
