r"""Total population of Finland's municipalities (Statistics Finland, 31 December) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` (pipeline/download_eurostat_population.py) covers Finland's NUTS regions; the municipalities
(LAU 2024, and the derived unit FIMERGE2026) had no population.

Source: StatFin table 11rh "Population according to citizenship by area" (population structure statistics, from
the population register; contents code "Population 31 Dec"), already downloaded and versioned by
pipeline/download_statfi_finland.py (data/raw/suomi/statfi_vaerak/, SOURCE.md, CC BY 4.0). Its citizenship item
"SSS" (TOTAL) is the total population of each municipality. Nothing new is downloaded: re-run
download_statfi_finland.py first to refresh the year.

Geography: the same mapping as transform_statfi_finland.py: municipality KU<nnn> -> LAU 2024 FI_<nnn> (name
checked); a municipality whose territory changed since the LAU 2024 reference date goes to its derived FIMERGE2026
unit when there is one (Mäntyharju + Pertunmaa, QUESTIONS.md Q27 = A) and otherwise gets no population (its LAU
polygon is no longer the municipality of the table). Check: the municipalities add up to the whole country.

NUTS 2024: Finland itself (NUTS 0 FI) gets the published WHOLE COUNTRY total; the NUTS 3 regions (maakunnat) and
NUTS 2 regions = sums of ALL the table's municipalities (merged ones included) through the GISCO LAU 2024 -> NUTS 2024
table (pipeline/population_nuts.py; nothing is split). This is exact only if every territory change since LAU 2024
stayed inside one NUTS 3 region: the script stops otherwise (today Mäntyharju and Pertunmaa, both in FI1DA). These
are newer than Eurostat's NUTS figures (1 January 2025), and national files win over the Eurostat ones in
build_dev_geojson.load_population.

Writes:
  data/processed/population/suomi_statfi_11rh.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_statfi_finland.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import population_nuts  # noqa: E402
import schema  # noqa: E402
import transform_statfi_finland as fi  # noqa: E402

SOURCE_ID = fi.SOURCE_ID
TABLE = "11rh"
OUT = schema.PROCESSED_DIR / "population" / "suomi_statfi_11rh.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(year: int, totals: dict[str, int], labels: dict[str, str], lau_names: dict[str, str],
          merged: set[str], derived: dict[str, str], country: int | None = None,
          links: dict[str, str] | None = None) -> pd.DataFrame:
    """totals/labels: {municipality number: total} / {number: name}; the country row is not included.
    country / links: the published WHOLE COUNTRY total and {LAU 2024 id: NUTS 3} (None = municipalities only)."""
    rows = []
    for n, total in totals.items():
        rid = f"FI_{n}"
        if rid not in lau_names:
            raise SystemExit(f"municipality {n} {labels[n]!r} not in LAU 2024")
        if fi.norm(labels[n]) not in {fi.norm(x) for x in lau_names[rid].split(" / ")}:
            raise SystemExit(f"municipality {n} {labels[n]!r} != LAU {lau_names[rid]!r}")
        if n in merged and n not in derived:
            continue
        rid, bv = (derived[n], fi.DERIVED_VERSION) if n in derived else (rid, "LAU2024")
        rows.append({"region_id": rid, "level": "LAU", "boundary_version": bv, "year": year,
                     "population": int(total), "source_id": SOURCE_ID})
    if links is not None and country is not None:
        if len({links.get(f"FI_{n}") for n in merged}) > 1:
            raise SystemExit(f"territory changes {sorted(merged)} cross NUTS 3 borders: NUTS sums would be wrong")
        if sum(totals.values()) != country:
            raise SystemExit("municipalities do not add up to the whole country")
        nuts = [("FI", "NUTS0", country),
                *population_nuts.nuts_sums({f"FI_{n}": v for n, v in totals.items()}, links)]
        rows += [{"region_id": r, "level": lvl, "boundary_version": "NUTS2024", "year": year,
                  "population": int(v), "source_id": SOURCE_ID} for r, lvl, v in nuts]
    df = pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["boundary_version", "region_id"])
    if df.duplicated(["boundary_version", "region_id"]).any():
        raise SystemExit("a region got two populations")
    return df.reset_index(drop=True)


def main() -> int:
    year, values, areas, _ = fi.read_extract(TABLE, fi.COUNTRY)
    totals, labels = {}, {}
    for code, label in areas.items():
        m = fi.MUNI_RE.match(code)
        if m:
            totals[m.group(1)] = values[(code, fi.TOTAL)]
            labels[m.group(1)] = label
        elif code != fi.COUNTRY_ROW:
            raise SystemExit(f"{TABLE}: unexpected area {code} {label!r}")
    if None in totals.values() or sum(totals.values()) != values[(fi.COUNTRY_ROW, fi.TOTAL)]:
        raise SystemExit(f"{TABLE}: municipalities do not add up to the whole country")
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    df = build(year, totals, labels, dict(zip(lau["region_id"], lau["name"])),
               fi.merged_municipalities(), fi.derived_units(), values[(fi.COUNTRY_ROW, fi.TOTAL)],
               population_nuts.lau_nuts3("FI_"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} regions ({len(totals)} municipalities in the table), "
          f"31 Dec {year}, by level {df.groupby('level').size().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
