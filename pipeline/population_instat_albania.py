r"""Total population of Albania and its prefectures (INSTAT, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Albania at 1 January 2025; INSTAT publishes its prefecture estimates at 1 January 2026.

Source: INSTAT workbook "Population on first January by prefecture and sex", downloaded by
pipeline/download_instat_population.py (data/raw/albania/instat_population/, SOURCE.md; not versioned). The
newest year column group is used, sub-column "Gjithsej/Total" (both sexes).

Geography (NUTS 2024): the 12 prefectures are the 12 NUTS 3 regions (matched by name ignoring diacritics, as
transform_instat_albania.py; an unmatched prefecture stops the script). Written:
  - NUTS 0 `AL` = the published total of Albania;
  - NUTS 3 = the published prefecture figures (checked: they add up to Albania exactly);
  - NUTS 2 = sums of their published prefectures (every prefecture is published, each lies in one NUTS 2 region;
    nothing is split; same rule as Croatia and Sweden).

Writes:
  data/processed/population/shqiperia_instat_population.csv   region_id, level, boundary_version, year,
                                                               population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_instat_albania.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_instat_albania as al  # noqa: E402

SOURCE_ID = "albania/instat_population"
RAW = schema.RAW_DIR / "albania" / "instat_population" / "population-1-january-by-prefecture-and-sex.xlsx"
OUT = schema.PROCESSED_DIR / "population" / "shqiperia_instat_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
COUNTRY = "Gjithsej/Total"


def read(path: Path = RAW) -> tuple[int, dict[str, int]]:
    """(year, prefecture name -> total population) for the newest year, both sexes; Albania under COUNTRY."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
    header = next(i for i, r in enumerate(rows) if r and isinstance(r[0], str) and r[0].startswith("Qarku"))
    years = {j: int(c) for j, c in enumerate(rows[header]) if isinstance(c, (int, float)) and 2000 < c < 2100}
    start = max(years, key=years.get)
    sub = rows[header + 1]
    col = next((j for j in range(start, min(start + 3, len(sub))) if str(sub[j] or "").strip() == COUNTRY), None)
    if col is None:
        raise SystemExit(f"no '{COUNTRY}' sub-column under year {years[start]}")
    values: dict[str, int] = {}
    for r in rows[header + 2:]:
        if not r or not isinstance(r[0], str) or r[col] is None:
            continue
        name = r[0].strip()
        if name.startswith("*"):
            continue
        if name in values:
            raise SystemExit(f"{name} given twice")
        values[name] = int(r[col])
    return years[start], values


def build(year: int, values: dict[str, int], codes: dict[str, str]) -> pd.DataFrame:
    if COUNTRY not in values:
        raise SystemExit(f"no row for {COUNTRY}")
    total = values[COUNTRY]
    prefectures = {codes[al.fold(n)]: v for n, v in values.items() if n != COUNTRY}   # KeyError = unmatched
    if set(prefectures) != set(codes.values()):
        raise SystemExit(f"prefectures missing: {sorted(set(codes.values()) - set(prefectures))}")
    if sum(prefectures.values()) != total:
        raise SystemExit(f"prefectures add up to {sum(prefectures.values())}, not Albania {total}")
    nuts2: dict[str, int] = {}
    for rid, v in prefectures.items():
        nuts2[rid[:4]] = nuts2.get(rid[:4], 0) + v
    rows = ([("AL", "NUTS0", total)]
            + [(r, "NUTS2", v) for r, v in sorted(nuts2.items())]
            + [(r, "NUTS3", v) for r, v in sorted(prefectures.items())])
    return pd.DataFrame([{"region_id": rid, "level": level, "boundary_version": "NUTS2024", "year": year,
                          "population": pop, "source_id": SOURCE_ID} for rid, level, pop in rows],
                        columns=POP_COLUMNS)


def main() -> int:
    year, values = read()
    out = build(year, values, al.prefecture_codes())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 1 Jan {year}; Albania {values[COUNTRY]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
