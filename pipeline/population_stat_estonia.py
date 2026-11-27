r"""Total population of Estonia's counties and municipalities (Statistics Estonia, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` (pipeline/download_eurostat_population.py) covers Estonia's NUTS 0/2/3 regions; the counties
(EHAK2017) and the 79 municipalities (LAU 2024) had no population.

Source: table RV068 "Population by citizenship and place of residence, 1 January" of Statistics Estonia, already
downloaded and versioned by pipeline/download_stat_estonia_register.py (data/raw/estonia/stat_register/, SOURCE.md,
CC BY-SA 4.0; population register statistics). Its citizenship item "Total" is the total population of each place
of residence. Nothing new is downloaded: re-run download_stat_estonia_register.py first to refresh the year.

Geography: the place-of-residence codes are matched to the map with transform_stat_estonia_register.geography()
(the same matching as the citizenship mode: counties -> EHAK2017, municipalities -> LAU2024 by EHAK code and
name). Checks: the 15 counties plus "County unknown" add up to "Whole country", and so do the municipalities with a
published figure plus "County unknown", and the five NUTS 3 regions plus "County unknown". A place published empty gets no population (1 Jan 2026: Toila rural municipality, all its RV068
cells are ".."; the other 78 municipalities still add up exactly), never an estimate.

NUTS 2024: RV068 publishes the five NUTS 3 regions itself (Northern, Central, Northeastern, Southern and Western
Estonia, matched by geography() to EE001, EE009, EE00A, EE008, EE004); their published totals are written as they
are. Estonia is a single NUTS 2 region, so NUTS 0 EE and NUTS 2 EE00 both get the published "Whole country" total
(same territory; nothing is summed or split). These are newer than Eurostat's NUTS figures (1 January 2025), and
national files win over the Eurostat ones in build_dev_geojson.load_population.

Writes:
  data/processed/population/estonia_stat_rv068.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_stat_estonia.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_stat_estonia_register as reg  # noqa: E402

SOURCE_ID = "estonia/stat_register"
TABLE = "RV068"
OUT = schema.PROCESSED_DIR / "population" / "estonia_stat_rv068.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
KEEP = {("EHAK2017", "county"), ("LAU2024", "LAU"), ("NUTS2024", "NUTS3")}
COUNTRY_REGIONS = {"EE": "NUTS0", "EE00": "NUTS2"}
TOTAL_EN = "Total"


def totals() -> tuple[int, dict[str, int], dict[str, str]]:
    """(year, {place code: total population}, {place code: English label}) from RV068."""
    year, data, cats, _, lab_en, _, place_en = reg.read_cells(TABLE)
    total = cats[0]
    if lab_en[total] != TOTAL_EN:
        raise SystemExit(f"{TABLE}: first citizenship item is {lab_en[total]!r}, expected {TOTAL_EN!r}")
    return year, {p: v[total] for p, v in data.items() if v[total] is not None}, place_en


def build(year: int, pops: dict[str, int], place_en: dict[str, str],
          geo: dict[str, tuple[str, str, str]]) -> pd.DataFrame:
    rows = []
    by_label = {}
    for code, label in place_en.items():
        key = label.lower()
        if key in geo and code in pops:
            by_label[code] = geo[key]
    for code, (rid, level, bv) in by_label.items():
        if (bv, level) in KEEP:
            rows.append({"region_id": rid, "level": level, "boundary_version": bv, "year": year,
                         "population": int(pops[code]), "source_id": SOURCE_ID})
    country = {label.lower(): c for c, label in place_en.items()}.get(reg.WHOLE_COUNTRY_EN.lower())
    if country in pops and any(r["level"] == "NUTS3" for r in rows):
        rows += [{"region_id": rid, "level": level, "boundary_version": "NUTS2024", "year": year,
                  "population": int(pops[country]), "source_id": SOURCE_ID} for rid, level in COUNTRY_REGIONS.items()]
    df = pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"])
    if df.duplicated(["boundary_version", "region_id"]).any():
        raise SystemExit("a region got two populations")
    return df.reset_index(drop=True)


def check(df: pd.DataFrame, pops: dict[str, int], place_en: dict[str, str]) -> None:
    code = {label.lower(): c for c, label in place_en.items()}
    country = pops[code[reg.WHOLE_COUNTRY_EN.lower()]]
    unknown = pops.get(code.get(reg.UNKNOWN_COUNTY_EN.lower(), ""), 0) or 0
    counties = df[df["level"] == "county"]
    munis = df[df["level"] == "LAU"]
    nuts3 = df[df["level"] == "NUTS3"]
    if len(nuts3) != 5:
        raise SystemExit(f"expected 5 NUTS 3 regions, got {len(nuts3)}")
    if nuts3["population"].sum() + unknown != country:
        raise SystemExit(f"NUTS 3 {nuts3['population'].sum()} + unknown {unknown} != country {country}")
    if len(counties) != 15:
        raise SystemExit(f"expected 15 counties, got {len(counties)}")
    if counties["population"].sum() + unknown != country:
        raise SystemExit(f"counties {counties['population'].sum()} + unknown {unknown} != country {country}")
    if munis["population"].sum() + unknown != country:
        raise SystemExit(f"municipalities {munis['population'].sum()} + unknown {unknown} != country {country}")


def main() -> int:
    year, pops, place_en = totals()
    df = build(year, pops, place_en, reg.geography())
    check(df, pops, place_en)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} regions "
          f"(by level {df.groupby('level').size().to_dict()}), 1 Jan {year}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
