r"""Total population of Latvia's municipalities (CSP population statistics, 1 January) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` (pipeline/download_eurostat_population.py) covers Latvia's NUTS regions; the municipalities and
State cities (LAU 2024, plus the merged Madona municipality of LVMERGE2025) had no population.

Source: CSP table IRV031 "Population number by citizenship and sex ... at the beginning of year", already
downloaded and versioned by pipeline/download_csp_latvia.py (data/raw/latvija/csp_register/, SOURCE.md). Its
citizenship item "TOTAL" (sex total) is the total population of each territorial unit. Nothing new is downloaded:
re-run download_csp_latvia.py first to refresh the year.

Geography: exactly the mapping of transform_csp_latvia.py (area code LV<7 digits> -> LAU 2024 LV_<7 digits> with
the Latvian name checked; Madona + Varakļāni, merged on 1 July 2025 -> LVMERGE2025 LV_0038001); the former LAU 2024
units Madona and Varakļāni, listed without figures, get no population. Check: the units add up exactly to the published
total of Latvia.

NUTS 2024: CSP publishes the five statistical regions (= NUTS 3 2024, codes LV00A, LV00B, LV00C, LV005, LV009) in
the same table; their published totals are written as they are (the pre-2024 regions LV006/LV007/LV008/LV003 are
listed without figures and skipped). Latvia is a single NUTS 2 region, so NUTS 0 LV and NUTS 2 LV00 both get the
published total of Latvia (same territory; nothing is summed or split), as transform_csp_latvia.COUNTRY_REGIONS
does for the map modes. Check: the NUTS 3 regions add up exactly to Latvia. These are newer than Eurostat's NUTS
figures (1 January 2025), and national files win over the Eurostat ones in build_dev_geojson.load_population.

Writes:
  data/processed/population/latvija_csp_irv031.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_csp_latvia.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_csp_latvia as lv  # noqa: E402

SOURCE_ID = lv.SOURCE_ID
TABLE, CAT = "IRV031", "CITIZEN"
OUT = schema.PROCESSED_DIR / "population" / "latvija_csp_irv031.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(year: int, totals: dict[str, int | None], targets: dict[str, tuple[str, str, str]]) -> pd.DataFrame:
    """totals: {CSP area code: published TOTAL}; targets: {area code: (region_id, level, boundary_version)}
    for the NUTS 3 and LAU / LVMERGE2025 units. NUTS 0 LV and NUTS 2 LV00 get the published total of Latvia."""
    country = totals[lv.COUNTRY_CODE]
    n3 = {code: t for code, t in targets.items() if t[1] == "NUTS3" and totals.get(code) is not None}
    if n3 and sum(totals[c] for c in n3) != country:
        raise SystemExit(f"NUTS 3 regions {sum(totals[c] for c in n3)} != Latvia {country}")
    units = {code: t for code, t in targets.items() if t[1] == "LAU"}
    # The former LAU 2024 units Madona and Varakļāni are still listed, without figures (merged on 1 July 2025):
    # units without a published total get no population; the sum check below proves nothing else is missing.
    units = {code: t for code, t in units.items() if totals.get(code) is not None}
    if sum(totals[c] for c in units) != totals[lv.COUNTRY_CODE]:
        raise SystemExit(f"units {sum(totals[c] for c in units)} != Latvia {totals[lv.COUNTRY_CODE]}")
    rows = [{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
             "population": int(totals[code]), "source_id": SOURCE_ID} for code, (rid, lvl, bv) in units.items()]
    if n3:
        rows += [{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                  "population": int(country), "source_id": SOURCE_ID}
                 for rid, (lvl, bv) in lv.COUNTRY_REGIONS.items()]
        rows += [{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                  "population": int(totals[code]), "source_id": SOURCE_ID} for code, (rid, lvl, bv) in n3.items()]
    df = pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"]).reset_index(drop=True)
    if df["region_id"].duplicated().any():
        raise SystemExit("two area codes map to the same region")
    return df


def main() -> int:
    reg = lv.catalog()
    nuts3 = set(reg.loc[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("LV"), "region_id"])
    lv_lau = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("LV_")]
    lau = {rid: lv.clean(n) for rid, n in zip(lv_lau["region_id"], lv_lau["name"])}
    merged = reg[reg["boundary_version"] == "LVMERGE2025"]
    derived = {rid: lv.clean(n) for rid, n in zip(merged["region_id"], merged["name"])}
    js = lv.load(lv.RAW / f"{TABLE}.lv.json")
    year = lv.year_of(js)
    if lv.ordered(js, CAT)[0] != lv.TOTAL:
        raise SystemExit(f"{TABLE}: first item is not the total")
    totals = {a: v[lv.TOTAL] for a, v in lv.cells(js, CAT).items()}
    targets = lv.regions(js["dimension"][lv.AREA]["category"]["label"], nuts3, lau, derived)
    out = build(year, totals, targets)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, year {year}, by level "
          f"{out.groupby('level').size().to_dict()}; "
          f"LAU 2024 without population: {sorted(set(lau) - set(out['region_id']))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
