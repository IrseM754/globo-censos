r"""Total population of Luxembourg (STATEC, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Luxembourg at 1 January 2025; STATEC publishes 1 January 2026.

Source: LUSTAT dataflow DF_B1113 "Population by nationalities in detail on 1st January" (population register RNPP,
STATEC and CTIE), already downloaded and versioned by pipeline/download_statec_luxembourg.py
(data/raw/luxembourg/statec_lustat/, SOURCE.md). Its code L01 "TOTAL POPULATION" is the total population of
Luxembourg. Nothing new is downloaded: re-run download_statec_luxembourg.py first to refresh the year.

Geography: Luxembourg is a single NUTS 2 and a single NUTS 3 region, so NUTS 0 LU, NUTS 2 LU00 and NUTS 3 LU000 all
get the published total (same territory; nothing is summed or split), as in transform_statec_luxembourg.py. Check:
the nationality leaves add up to the total (transform_statec_luxembourg.leaves). Newer than Eurostat (national files
win in build_dev_geojson.load_population). There are no Luxembourgish communes in the LAU 2024 geometry.

Writes:
  data/processed/population/luxembourg_statec_b1113.csv   region_id, level, boundary_version, year, population,
                                                           source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_statec_luxembourg.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statec_luxembourg as lu  # noqa: E402

SOURCE_ID = lu.SOURCE_ID
OUT = schema.PROCESSED_DIR / "population" / "luxembourg_statec_b1113.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(year: int, total: float) -> pd.DataFrame:
    if not total or pd.isna(total) or total <= 0:
        raise SystemExit(f"no published total population: {total}")
    return pd.DataFrame([{"region_id": rid, "level": level, "boundary_version": "NUTS2024", "year": year,
                          "population": int(round(total)), "source_id": SOURCE_ID}
                         for level, rid in lu.REGIONS.items()], columns=POP_COLUMNS)


def main() -> int:
    _, _, year, total = lu.leaves()   # also checks that the leaves add up to the total
    out = build(year, total)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 1 Jan {year}; Luxembourg {int(total)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
