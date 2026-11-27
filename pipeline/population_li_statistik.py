r"""Total population of Liechtenstein and its municipalities (Office of Statistics, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Liechtenstein (LI = LI00 = LI000) at 1 January 2025; the 11 municipalities (LAU 2024) had
no population.

Source: table 2.1.5 "Ständige Bevölkerung nach Staatsbürgerschaft, Geschlecht und Wohngemeinde" of the yearly
publication "Bevölkerungsstand" (permanent resident population, population register, 31 December), already
downloaded and versioned by pipeline/download_li_statistik.py (data/raw/liechtenstein/statistik_bevoelkerungsstand/,
SOURCE.md, CC BY 4.0). Its "Total" row is the total population of Liechtenstein and of each municipality. Nothing new
is downloaded: re-run download_li_statistik.py first to refresh the year.

Geography: as transform_li_statistik.py — LI (NUTS 0), LI00 (NUTS 2) and LI000 (NUTS 3), which are all the whole
country, get the published total (31 Dec, newer than Eurostat's 1 Jan of the same year; national files win over the
Eurostat ones in build_dev_geojson.load_population); the 11 municipalities are matched by name to LAU 2024
LI_LI0000xxxx. Check: the municipalities add up exactly to the published total.

Writes:
  data/processed/population/liechtenstein_statistik.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_li_statistik.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_li_statistik as li  # noqa: E402

SOURCE_ID = li.SOURCE_ID
OUT = schema.PROCESSED_DIR / "population" / "liechtenstein_statistik.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
COUNTRY = [("LI", "NUTS0"), ("LI00", "NUTS2"), ("LI000", "NUTS3")]


def build(year: int, totals: pd.Series, lau: dict[str, str]) -> pd.DataFrame:
    """totals: published 'Total' row indexed by 'Total' and the municipality names; lau: {name: LAU 2024 code}."""
    munis = [n for n in totals.index if n != "Total"]
    if set(munis) != set(lau):
        raise SystemExit(f"municipalities differ from LAU 2024: {set(munis) ^ set(lau)}")
    if totals[munis].sum() != totals["Total"]:
        raise SystemExit(f"municipalities {totals[munis].sum()} != Liechtenstein {totals['Total']}")
    rows = [(rid, lvl, "NUTS2024", totals["Total"]) for rid, lvl in COUNTRY]
    rows += [(lau[m], "LAU", "LAU2024", totals[m]) for m in munis]
    df = pd.DataFrame([{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                        "population": int(round(v)), "source_id": SOURCE_ID} for rid, lvl, bv, v in rows],
                      columns=POP_COLUMNS)
    return df.sort_values(["boundary_version", "region_id"]).reset_index(drop=True)


def main() -> int:
    year, _, _, totals = li.read()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau = cat[cat["region_id"].str.startswith("LI_")].set_index("name")["region_id"].to_dict()
    out = build(year, totals, lau)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}, Liechtenstein {int(totals['Total'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
