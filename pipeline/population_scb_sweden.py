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
NUTS 2024: Sweden itself (NUTS 0 SE) gets the published national total ("00"); each of the 21 counties (2-digit
codes) is exactly one NUTS 3 region (checked through the GISCO LAU 2024 -> NUTS 2024 table: every municipality of a
county lies in the same NUTS 3 and no NUTS 3 holds two counties), so NUTS 3 gets the published county total, not a
sum of noisy municipality cells; the 8 NUTS 2 regions = sums of their published county totals (nothing is split).
These are newer than Eurostat's NUTS figures (1 January 2025), and national files win over the Eurostat ones in
build_dev_geojson.load_population.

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
import population_nuts  # noqa: E402
import schema  # noqa: E402
import transform_scb_sweden as se  # noqa: E402

SOURCE_ID = se.SOURCE_ID
TABLE = "FolkmRegFlandKCKM"
OUT = schema.PROCESSED_DIR / "population" / "sverige_scb_folkmregfland.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def county_nuts3(links: dict[str, str]) -> dict[str, str]:
    """{county code: NUTS 3} from {LAU 2024 id: NUTS 3}; stops unless counties and NUTS 3 match one to one."""
    out: dict[str, set[str]] = {}
    for lau_id, n3 in links.items():
        out.setdefault(lau_id[3:5], set()).add(n3)
    if any(len(v) != 1 for v in out.values()):
        raise SystemExit(f"a county spans several NUTS 3 regions: {out}")
    flat = {k: v.pop() for k, v in out.items()}
    if len(set(flat.values())) != len(flat):
        raise SystemExit("a NUTS 3 region holds several counties")
    return flat


def build(year: int, totals: dict[str, float], national: float, lau_ids: set[str],
          links: dict[str, str] | None = None) -> pd.DataFrame:
    """totals: {region code: published total} (country "00", counties of 2 digits, municipalities of 4);
    links: {LAU 2024 id: NUTS 3} (None = municipalities only)."""
    munis = {k: v for k, v in totals.items() if len(k) == 4}
    ids = {f"SE_{k}" for k in munis}
    if ids != lau_ids:
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(ids ^ lau_ids)}")
    if any(pd.isna(v) for v in munis.values()):
        raise SystemExit("a municipality has no published total")
    se.check_total("municipalities vs Sweden", national, sum(munis.values()))
    rows = [{"region_id": f"SE_{k}", "level": "LAU", "boundary_version": "LAU2024", "year": year,
             "population": int(round(v)), "source_id": SOURCE_ID} for k, v in munis.items()]
    if links is not None:
        c2n = county_nuts3(links)
        counties = {k: v for k, v in totals.items() if len(k) == 2 and k != "00"}
        if set(counties) != set(c2n) or any(pd.isna(v) for v in counties.values()):
            raise SystemExit(f"counties differ from the LAU 2024 -> NUTS 3 table: {sorted(set(counties) ^ set(c2n))}")
        se.check_total("counties vs Sweden", national, sum(counties.values()))
        n3 = {c2n[k]: v for k, v in counties.items()}
        n2: dict[str, float] = {}
        for nid, v in n3.items():
            n2[nid[:4]] = n2.get(nid[:4], 0.0) + v
        nuts = [("SE", "NUTS0", national), *((r, "NUTS3", v) for r, v in n3.items()),
                *((r, "NUTS2", v) for r, v in n2.items())]
        rows += [{"region_id": r, "level": lvl, "boundary_version": "NUTS2024", "year": year,
                  "population": int(round(v)), "source_id": SOURCE_ID} for r, lvl, v in nuts]
    return (pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"])
            .reset_index(drop=True))


def main() -> int:
    df, _, year = se.cube(TABLE)
    t = df[df["Fodelseregion"] == "TOTfod"].set_index("Region")["value"]
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    out = build(year, t.to_dict(), float(t["00"]), set(lau.loc[lau["region_id"].str.startswith("SE_"), "region_id"]),
                population_nuts.lau_nuts3("SE_"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}, "
          f"by level {out.groupby('level').size().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
