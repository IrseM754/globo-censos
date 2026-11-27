r"""Total population of the Netherlands' municipalities (CBS StatLine, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` (pipeline/download_eurostat_population.py) covers the Dutch NUTS regions; the 342 municipalities
(LAU 2024) had no population.

Source: CBS StatLine table 85644NED "Bevolking; nationaliteit, regio" (municipal population registers, BRP),
already downloaded and versioned by pipeline/download_cbs_netherlands.py (data/raw/nederland/cbs_statline/,
SOURCE.md). Its nationality item "T001059 Totaal" (all nationalities, Dutch and stateless/unknown included; sex and
age totals) is the total population of each municipality. Nothing new is downloaded: re-run
download_cbs_netherlands.py first to refresh the year.

Geography: CBS code GMxxxx -> LAU 2024 NL_GMxxxx (checked one to one, as in transform_cbs_netherlands.py). Check:
the municipalities add up exactly to the published Netherlands total (NL01). The Netherlands itself (NUTS 0 NL) gets
the published NL01 total; the 40 COROP regions (NUTS 3) and 12 provinces (NUTS 2) = sums of their municipalities
through the GISCO LAU 2024 -> NUTS 2024 table (pipeline/population_nuts.py; LAU nests exactly in NUTS, nothing is
split). These are newer than Eurostat's NUTS figures (1 January 2025), and national files win over the Eurostat
ones in build_dev_geojson.load_population.

Writes:
  data/processed/population/nederland_cbs_85644ned.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_cbs_netherlands.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import population_nuts  # noqa: E402
import schema  # noqa: E402
import transform_cbs_netherlands as nl  # noqa: E402

SOURCE_ID = "nederland/cbs_statline"
OUT = schema.PROCESSED_DIR / "population" / "nederland_cbs_85644ned.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(year: int, totals: dict[str, float], lau_ids: set[str],
          links: dict[str, str] | None = None) -> pd.DataFrame:
    """totals: {CBS region code: published total} ("NL01" = the Netherlands, "GMxxxx" = municipalities);
    links: {LAU 2024 id: NUTS 3} (None = municipalities only)."""
    munis = {k: v for k, v in totals.items() if k.startswith("GM")}
    ids = {f"NL_{k}" for k in munis}
    if ids != lau_ids:
        raise SystemExit(f"municipalities differ from LAU 2024: {sorted(ids ^ lau_ids)}")
    if abs(sum(munis.values()) - totals["NL01"]) > 0.5:
        raise SystemExit(f"municipalities {sum(munis.values())} != Netherlands {totals['NL01']}")
    rows = [{"region_id": f"NL_{k}", "level": "LAU", "boundary_version": "LAU2024", "year": year,
             "population": int(v), "source_id": SOURCE_ID} for k, v in munis.items()]
    if links is not None:
        nuts = [("NL", "NUTS0", totals["NL01"]),
                *population_nuts.nuts_sums({f"NL_{k}": v for k, v in munis.items()}, links)]
        rows += [{"region_id": r, "level": lvl, "boundary_version": "NUTS2024", "year": year,
                  "population": int(v), "source_id": SOURCE_ID} for r, lvl, v in nuts]
    return (pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"])
            .reset_index(drop=True))


def main() -> int:
    rows = nl.load("85644NED.data")
    years = {r["Perioden"][:4] for r in rows}
    if len(years) != 1:
        raise SystemExit(f"85644NED: periods of different years {sorted(years)}")
    # Same reader as the transform; it keeps the country (NL01) and the municipalities (GM...).
    values = nl.region_values(rows, "Nationaliteit")
    totals = {reg: vals[nl.NAT["total"]] for reg, vals in values.items()}
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    out = build(int(years.pop()), totals, set(lau.loc[lau["region_id"].str.startswith("NL_"), "region_id"]),
                population_nuts.lau_nuts3("NL_"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, year {out['year'].iloc[0]}, "
          f"by level {out.groupby('level').size().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
