r"""Total population of Sweden's municipalities (SCB, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` (pipeline/download_eurostat_population.py) covers Sweden's NUTS regions; the 290 municipalities
(LAU 2024) had no population.

Source: SCB table BE0101E/FolkmRegFlandKCKM "Population by region and country of birth" (population register,
31 December), already downloaded and versioned by pipeline/download_scb_sweden.py (data/raw/sverige/scb/,
SOURCE.md). Its published "total" item (TOTfod) is the total population of each municipality. Nothing new is
downloaded: re-run download_scb_sweden.py first to refresh the year.

From 2025 SCB protects every cell with a small random noise (Cell Key Method), so the published municipality totals
need not add up exactly to the published national total: the check accepts the same tolerance as
transform_scb_sweden.py, and the published municipality figures are written as they are.

Geography: municipality code xxxx -> LAU 2024 SE_xxxx (the 2026 division; checked one to one, as in the transform).

Writes:
  data/processed/population/sverige_scb_folkmregfland.csv   region_id, level, boundary_version, year, population,
                                                            source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_scb_sweden.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_scb_sweden as se  # noqa: E402

SOURCE_ID = se.SOURCE_ID
TABLE = "FolkmRegFlandKCKM"
OUT = schema.PROCESSED_DIR / "population" / "sverige_scb_folkmregfland.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(year: int, totals: dict[str, float], national: float, lau_ids: set[str]) -> pd.DataFrame:
    """totals: {region code: published total} (country "00", counties of 2 digits, municipalities of 4)."""
    munis = {k: v for k, v in totals.items() if len(k) == 4}
    ids = {f"SE_{k}" for k in munis}
    if ids != lau_ids:
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(ids ^ lau_ids)}")
    if any(pd.isna(v) for v in munis.values()):
        raise SystemExit("a municipality has no published total")
    se.check_total("municipalities vs Sweden", national, sum(munis.values()))
    rows = [{"region_id": f"SE_{k}", "level": "LAU", "boundary_version": "LAU2024", "year": year,
             "population": int(round(v)), "source_id": SOURCE_ID} for k, v in munis.items()]
    return pd.DataFrame(rows, columns=POP_COLUMNS).sort_values("region_id").reset_index(drop=True)


def main() -> int:
    df, _, year = se.cube(TABLE)
    t = df[df["Fodelseregion"] == "TOTfod"].set_index("Region")["value"]
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    out = build(year, t.to_dict(), float(t["00"]), set(lau.loc[lau["region_id"].str.startswith("SE_"), "region_id"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} municipalities, 31 Dec {year}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
