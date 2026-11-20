"""England and Wales Census 2021 topic summaries (ONS via Nomis) -> common format (QUESTIONS.md Q25 = A).

Files: see data/raw/uk/ons_census2021_ew/SOURCE.md (pipeline/download_nomis_ew.py).
  TS021 Ethnic group               -> culture/ethnicity        (19 detailed groups)
  TS030 Religion                   -> religion/religion        (9, incl. "Not answered")
  TS024 Main language (detailed)   -> language/main_language   (own mode, Q25: not mother tongue; residents 3+)
  TS004 Country of birth           -> culture/country_of_birth (11 groups as published)
  TS005 Passports held             -> culture/passports_held   (own mode: passport, not legal citizenship)

Categories are hierarchical in Nomis ("White: Irish" under "White"); only the most detailed categories (those
with no sub-category) are written, with their full published label, so each table is a partition of the
total. ONS perturbs cells (cell key method), yet within each geography the detailed categories add up exactly
to the published total "Total: All usual residents..." (checked); share = value / total. Zeros not written.

Geography:
  318 local authorities (as of April 2023, GSS codes) -> UKLAD2023 / local_authority (codes checked equal)
  9 English regions (E12000001-9) and Wales (W92000004) -> UKITL2021 / ITL1 TLC..TLK, TLL. The regional rows
    are published values (perturbed independently, so they differ by a few persons from the sum of the local
    authorities); the region -> ITL1 match is checked by name and by the local authority sums (< 0.1 %).
  Scotland and Northern Ireland (S12/N09 local authorities, TLM/TLN): not in this source -> 'no data'.
  England and Wales / England (no UK country geometry) are not written.

Writes data/processed/uk_ons_census2021_ew.parquet.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "uk/ons_census2021_ew"
RAW = schema.RAW_DIR / "uk" / "ons_census2021_ew"
OUT = schema.PROCESSED_DIR / "uk_ons_census2021_ew.parquet"
YEAR = 2021
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
# table -> (layer, variable)
TABLES = {
    "TS021": ("culture", "ethnicity"),
    "TS030": ("religion", "religion"),
    "TS024": ("language", "main_language"),
    "TS004": ("culture", "country_of_birth"),
    "TS005": ("culture", "passports_held"),
}
# Nomis region / country code -> ITL1 2021 code
REGION_ITL1 = {f"E1200000{i}": f"TL{c}" for i, c in zip(range(1, 10), "CDEFGHIJK")} | {"W92000004": "TLL"}
MAX_REL_DIFF = 0.001


def read(table: str, geo_type: int) -> pd.DataFrame:
    """Nomis CSV -> DataFrame (code, name, category, value), category order as published."""
    df = pd.read_csv(RAW / f"{table}_TYPE{geo_type}.csv", dtype={"OBS_VALUE": "Int64"})
    name_col = next(c for c in df.columns if re.fullmatch(r"C2021_\w+_NAME", c))
    if (df["MEASURES"] != 20100).any() or df["OBS_VALUE"].isna().any():
        raise ValueError(f"{table}: unexpected measure or empty value")
    return pd.DataFrame({"code": df["GEOGRAPHY_CODE"], "name": df["GEOGRAPHY_NAME"],
                         "category": df[name_col].map(lambda s: " ".join(str(s).split())),
                         "value": df["OBS_VALUE"].astype(int)})


def leaves(categories: list[str]) -> tuple[str, list[str]]:
    """(total label, detailed categories) from the published category list (total first)."""
    total, cats = categories[0], categories[1:]
    if not total.startswith("Total:"):
        raise ValueError(f"first category is not the total: {total!r}")
    return total, [c for c in cats if not any(o.startswith(c + ": ") for o in cats)]


def partition(df: pd.DataFrame, total: str, cats: list[str]) -> dict[str, tuple[int, dict[str, int]]]:
    """{code: (total, {category: value})}, checking the detailed categories add up to the total."""
    out = {}
    for code, g in df.groupby("code", sort=False):
        v = dict(zip(g["category"], g["value"]))
        vals = {c: int(v[c]) for c in cats}
        t = int(v[total])
        if t <= 0 or sum(vals.values()) != t:
            raise ValueError(f"{code}: categories add up to {sum(vals.values())}, total {t}")
        out[code] = (t, vals)
    return out


def check_regions(lad: dict, reg: dict, lad_itl: dict[str, str], itl_names: dict[str, str],
                  reg_names: dict[str, str]) -> None:
    """Region -> ITL1 by name, and the region totals within MAX_REL_DIFF of the local authority sums."""
    for code, itl in REGION_ITL1.items():
        a = re.sub(r"\s*\(England\)$", "", itl_names[itl]).casefold()
        if a != reg_names[code].casefold():
            raise ValueError(f"{code} {reg_names[code]!r} does not match ITL1 {itl} {itl_names[itl]!r}")
        s = sum(t for c, (t, _) in lad.items() if lad_itl[c] == itl)
        if abs(s - reg[code][0]) > MAX_REL_DIFF * reg[code][0]:
            raise ValueError(f"{code}: total {reg[code][0]} far from local authority sum {s}")


def transform() -> pd.DataFrame:
    cat_lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    lad_itl = dict(pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD_VERSION}.itl2021.csv", dtype=str).values)
    itl_names = dict(zip(cat_itl["region_id"], cat_itl["name"]))
    ew_lads = {c for c in cat_lad["region_id"] if c[0] in "EW"}
    rows = []
    for table, (layer, variable) in TABLES.items():
        lad_df, reg_df = read(table, 424), read(table, 480)
        total, cats = leaves(list(dict.fromkeys(lad_df["category"])))
        if leaves(list(dict.fromkeys(reg_df["category"]))) != (total, cats):
            raise ValueError(f"{table}: categories differ between geography types")
        lad, reg = partition(lad_df, total, cats), partition(reg_df, total, cats)
        if set(lad) != ew_lads:
            raise ValueError(f"{table}: local authority codes differ from {LAD_VERSION} (E/W)")
        if set(reg) != set(REGION_ITL1):
            raise ValueError(f"{table}: region codes {sorted(reg)}")
        check_regions(lad, reg, lad_itl, itl_names, dict(zip(reg_df["code"], reg_df["name"])))
        units = [(c, LAD_LEVEL, LAD_VERSION, *lad[c]) for c in sorted(lad)] + \
                [(REGION_ITL1[c], ITL_LEVEL, ITL_VERSION, *reg[c]) for c in sorted(reg)]
        for rid, lvl, bv, t, vals in units:
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / t, source_id=SOURCE_ID)
                     for c, v in vals.items() if v]
        covered = {r["region_id"] for r in rows if r["variable"] == variable}
        for bv, lvl, ids in ((LAD_VERSION, LAD_LEVEL, cat_lad["region_id"]),
                             (ITL_VERSION, ITL_LEVEL, cat_itl["region_id"])):
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in ids if rid not in covered]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict(), "categories")
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
