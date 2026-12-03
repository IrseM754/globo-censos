"""England and Wales, 2011 Census (ONS via Nomis; download_nomis_ew_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/uk/ons_census2021_ew_timeline/2011/<table>_TYPE{464,480,499}.csv
Writes  data/processed/uk_ons_census2021_ew_timeline.parquet

The 2011 counterparts of four modes of transform_nomis_ew.py (same layers and variables):
  KS201EW Ethnic group              -> culture/ethnicity        (18 groups)
  KS209EW Religion                  -> religion/religion        (9, incl. "Religion not stated")
  QS204EW Main language (detailed)  -> language/main_language   (usual residents aged 3 and over)
  KS204EW Country of birth          -> culture/country_of_birth (as published: England, Wales... Other countries)
Categories as published in 2011 (they differ in wording from 2021). Each table is reduced to its most detailed
cells: the total (first cell) and every aggregate are dropped, i.e. a cell other cells extend ("White" for
"White: Irish"), a cell named "<group>: Total", and the aggregates without that naming listed in AGGREGATES
("Has religion" = the religions; "United Kingdom" = England + Northern Ireland + Scotland + Wales + United Kingdom
not otherwise specified). The remaining cells must add up exactly to the total in every geography (2011 census
tables are not perturbed; checked).

Geography: local authorities "prior to April 2015" (TYPE464: Nomis gives the 2011 figures for the codes in use
before April 2015, e.g. the 2013-2014 codes of Gateshead, Northumberland, East Hertfordshire and Stevenage). ONS
issues a new GSS code whenever a local authority's boundary changes, so a code that is still a code of UKLAD2023 has
the same territory: those 307 are kept; the 11 UKLAD2023 units created by the mergers of 2019-2023 (Bournemouth,
Christchurch and Poole, Dorset, Buckinghamshire, North and West Northamptonshire, Cumberland, Westmorland and
Furness, North Yorkshire, Somerset, East and West Suffolk) get 'no data'. The 9 English regions and Wales
-> ITL1 as in the base transform (published rows, unchanged since 2011; checked against the local-authority sums).
Scotland and Northern Ireland: not in this source -> 'no data'. Nation level (QUESTIONS.md Q122): England = the
published E92000001 row of the "countries" geography (TYPE499), Wales = the TLL rows re-coded (as the base transform).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_nomis_ew as base  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/ons_census2021_ew_timeline"
RAW = schema.RAW_DIR / "uk" / "ons_census2021_ew_timeline"
OUT = schema.PROCESSED_DIR / "uk_ons_census2021_ew_timeline.parquet"
YEAR = 2011
TABLES = {"KS201EW": ("culture", "ethnicity"), "KS209EW": ("religion", "religion"),
          "QS204EW": ("language", "main_language"), "KS204EW": ("culture", "country_of_birth")}
AGGREGATES = {"KS209EW": {"Has religion"}, "KS204EW": {"United Kingdom"}}


def read(table: str, geo: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / str(YEAR) / f"{table}_{geo}.csv", dtype={"OBS_VALUE": "Int64"})
    if (df["MEASURES"] != 20100).any() or df["OBS_VALUE"].isna().any() or (df["DATE"] != YEAR).any():
        raise ValueError(f"{table} {geo}: unexpected measure, date or empty value")
    return pd.DataFrame({"code": df["GEOGRAPHY_CODE"], "name": df["GEOGRAPHY_NAME"],
                         "category": df["CELL_NAME"].map(lambda s: " ".join(str(s).split())),
                         "value": df["OBS_VALUE"].astype(int)})


def leaves(table: str, categories: list[str]) -> tuple[str, list[str]]:
    total, cats = categories[0], categories[1:]
    if not total.startswith("All "):
        raise ValueError(f"{table}: first cell is not the total: {total!r}")
    return total, [c for c in cats if not c.endswith(": Total") and c not in AGGREGATES.get(table, set())
                   and not any(o.startswith(c + ": ") for o in cats)]


def transform() -> pd.DataFrame:
    cat_lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{base.LAD_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{base.ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    itl_names = dict(zip(cat_itl["region_id"], cat_itl["name"]))
    lad_ids = set(cat_lad["region_id"])
    rows, england = [], []
    for table, (layer, variable) in TABLES.items():
        lad_df, reg_df = read(table, "TYPE464"), read(table, "TYPE480")
        england += base.published_england(table, "TYPE499", reg_df, layer, variable, YEAR, SOURCE_ID, read,
                                          lambda c, t=table: leaves(t, c), base.partition)
        total, cats = leaves(table, list(dict.fromkeys(lad_df["category"])))
        if leaves(table, list(dict.fromkeys(reg_df["category"]))) != (total, cats):
            raise ValueError(f"{table}: categories differ between geography types")
        lad_all, reg = base.partition(lad_df, total, cats), base.partition(reg_df, total, cats)
        if set(reg) != set(base.REGION_ITL1):
            raise ValueError(f"{table}: region codes {sorted(reg)}")
        reg_names = dict(zip(reg_df["code"], reg_df["name"]))
        for code, itl in base.REGION_ITL1.items():
            a = base.re.sub(r"\s*\(England\)$", "", itl_names[itl]).casefold()
            if a not in (reg_names[code].casefold(), reg_names[code].casefold() + " of england"):
                raise ValueError(f"{code} {reg_names[code]!r} does not match ITL1 {itl} {itl_names[itl]!r}")
        ew_total = sum(t for t, _ in lad_all.values())
        if ew_total != sum(t for t, _ in reg.values()):
            raise ValueError(f"{table}: local authorities {ew_total} != regions {sum(t for t, _ in reg.values())}")
        lad = {c: v for c, v in lad_all.items() if c in lad_ids}
        units = [(c, base.LAD_LEVEL, base.LAD_VERSION, *lad[c]) for c in sorted(lad)] + \
                [(base.REGION_ITL1[c], base.ITL_LEVEL, base.ITL_VERSION, *reg[c]) for c in sorted(reg)]
        for rid, lvl, bv, t, vals in units:
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / t, source_id=SOURCE_ID)
                     for c, v in vals.items() if v]
        covered = {r["region_id"] for r in rows if r["variable"] == variable}
        for bv, lvl, ids in ((base.LAD_VERSION, base.LAD_LEVEL, cat_lad["region_id"]),
                             (base.ITL_VERSION, base.ITL_LEVEL, cat_itl["region_id"])):
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in ids if rid not in covered]
        print(table, variable, len(cats), "categories;", len(lad), "of", len(lad_all), "2011 local authorities kept")
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return pd.concat([df, uk_nation.nation_rows(df, pd.DataFrame(england, columns=schema.COLUMNS))],
                     ignore_index=True)


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
