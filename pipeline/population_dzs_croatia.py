r"""Total population of Croatia and its counties (DZS estimates, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Croatia at 1 January 2025; the Croatian Bureau of Statistics (DZS) publishes its county
estimates at 31 December 2025.

Source: DZS workbook "Population - overview by counties", sheet 7.4.4 "Population estimate, by age groups and sex,
by counties, end of year", downloaded and versioned by pipeline/download_dzs_population.py
(data/raw/hrvatska/dzs_population/, SOURCE.md). The newest "31 December <year>" column group is used, sub-column
"Total" (both sexes), rows with age "Ukupno" (all ages).

Geography (NUTS 2024): the 21 counties are the 21 NUTS 3 regions (matched by name with the same rule as
transform_dzs_croatia.py; an unmatched county stops the script). Written:
  - NUTS 0 `HR` = the published total of the Republic of Croatia;
  - NUTS 3 = the published county figures (checked: they add up to Croatia exactly);
  - NUTS 2 = sums of their published counties (every county is published, each lies in one NUTS 2 region; nothing
    is split; same rule as Sweden and Norway).

Writes:
  data/processed/population/hrvatska_dzs_population.csv   region_id, level, boundary_version, year, population,
                                                           source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_dzs_croatia.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_dzs_croatia as hr  # noqa: E402

SOURCE_ID = "hrvatska/dzs_population"
RAW = schema.RAW_DIR / "hrvatska" / "dzs_population" / "stanovnistvo-pregled-po-zupanijama.xlsx"
SHEET = "7.4.4."
OUT = schema.PROCESSED_DIR / "population" / "hrvatska_dzs_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
COUNTRY = "Republika Hrvatska"


def read(path: Path = RAW) -> tuple[int, dict[str, int]]:
    """(year, Croatian name -> total population) for the newest end-of-year column, all ages, both sexes."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = [list(r) for r in wb[SHEET].iter_rows(values_only=True)]
    header = next(i for i, r in enumerate(rows)
                  if any(isinstance(c, str) and re.search(r"31 December \d{4}", c) for c in r))
    years = {j: int(re.search(r"31 December (\d{4})", c).group(1)) for j, c in enumerate(rows[header])
             if isinstance(c, str) and re.search(r"31 December \d{4}", c)}
    col = max(years, key=years.get)
    sub = str(rows[header + 1][col] or "")
    if "Total" not in sub:
        raise SystemExit(f"{SHEET}: column {col} is {sub!r}, expected the 'Total' sub-column")
    values: dict[str, int] = {}
    for r in rows[header + 2:]:
        if r[0] and isinstance(r[2], str) and r[2].strip() == "Ukupno":
            name = str(r[0]).strip()
            if name in values:
                raise SystemExit(f"{SHEET}: {name} given twice")
            values[name] = int(r[col])
    return years[col], values


def build(year: int, values: dict[str, int], codes: dict[str, str]) -> pd.DataFrame:
    if COUNTRY not in values:
        raise SystemExit(f"no row for {COUNTRY}")
    total = values[COUNTRY]
    counties = {codes[hr.norm(n)]: v for n, v in values.items() if n != COUNTRY}   # KeyError = unmatched county
    if set(counties) != set(codes.values()):
        raise SystemExit(f"counties missing: {sorted(set(codes.values()) - set(counties))}")
    if sum(counties.values()) != total:
        raise SystemExit(f"counties add up to {sum(counties.values())}, not Croatia {total}")
    nuts2: dict[str, int] = {}
    for rid, v in counties.items():
        nuts2[rid[:4]] = nuts2.get(rid[:4], 0) + v
    rows = ([("HR", "NUTS0", total)] + [(r, "NUTS2", v) for r, v in sorted(nuts2.items())]
            + [(r, "NUTS3", v) for r, v in sorted(counties.items())])
    return pd.DataFrame([{"region_id": rid, "level": level, "boundary_version": "NUTS2024", "year": year,
                          "population": pop, "source_id": SOURCE_ID} for rid, level, pop in rows],
                        columns=POP_COLUMNS)


def main() -> int:
    year, values = read()
    out = build(year, values, hr.county_codes())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}; Croatia {values[COUNTRY]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
