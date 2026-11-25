"""Estonia population register statistics by ethnic nationality and county (Statistics Estonia RV0222U,
1 January of the latest year) -> common format.

Reads   data/raw/estonia/stat_register/RV0222U.{en,et}.json   (download_stat_estonia_register.py)
Writes  data/processed/estonia_stat_register.csv and the .labels_en.json sidecar

QUESTIONS.md Q48: the newest official figure wins where it is published. This table is published for the whole
country and the 15 counties only, so it replaces the 2021 census ethnicity at those levels (NUTS0 EE, NUTS2 EE00 =
same territory, county `EE_<EHAK>` on EHAK2017); the municipalities (LAU) and the NUTS 3 regions keep the census
(transform_stat_estonia.py no longer writes census ethnicity at country and county level). A register figure is
never spread over smaller units.

Categories: `category` = Estonian label as published (leading hierarchy dots removed); English label of the same
code from the English extract -> sidecar. "Rahvused kokku" (total) is not a category. "Muud rahvused" (Other ethnic
nationalities) is the sum of the eleven nationalities listed under it and of those not listed: the listed ones are
used and the rest is the explicit residual OTHER_RESIDUAL = "Muud rahvused" - sum of the listed ones (difference of
published figures, as the residuals of QUESTIONS.md Q16 = B). "Rahvus teadmata" (unknown) is kept as published.
The sub-items Tallinn and Tartu city and "Maakond teadmata" (county unknown) are not regions on the map; the 15
counties plus "county unknown" must add up exactly to the country, category by category (checked).

Shares = value / published total (the partition adds up exactly; checked). Every other NUTS 0 / NUTS 2 region of
the NUTS 2024 catalogue gets an explicit 'no data' row.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "estonia/stat_register"
RAW = schema.RAW_DIR / "estonia" / "stat_register"
TABLE = "RV0222U"
OUT = schema.PROCESSED_DIR / "estonia_stat_register.csv"
LABELS_OUT = schema.PROCESSED_DIR / "estonia_stat_register.labels_en.json"
LAYER, VARIABLE = "culture", "ethnicity"
COUNTY_DIM, CAT_DIM, YEAR_DIM = "Maakond", "Rahvus", "Aasta"
COUNTRY_CODE = "00"
UNKNOWN_COUNTY = "unk"
SUB_ITEMS = {"784", "793"}  # Tallinn, Tartu city (inside Harju and Tartu county)
COUNTRY_REGIONS = [("EE", "NUTS0", "NUTS2024"), ("EE00", "NUTS2", "NUTS2024")]
COUNTY_VERSION = "EHAK2017"
TOTAL, OTHER = "Rahvused kokku", "Muud rahvused"
OTHER_RESIDUAL = "Other ethnic nationalities (not listed separately)"


def clean(s) -> str:
    return " ".join(str(s).split()).lstrip(".").strip()


def load(lang: str) -> dict:
    return json.loads((RAW / f"{TABLE}.{lang}.json").read_text(encoding="utf-8-sig"))


def ordered(js: dict, dim: str) -> list[str]:
    idx = js["dimension"][dim]["category"]["index"]
    return sorted(idx, key=idx.get)


def table() -> tuple[int, dict[str, dict[str, int]], dict[str, str], dict[str, str], list[str]]:
    """(year, {county code: {category code: value}}, et labels, en labels, category codes in order)."""
    en, et = load("en"), load("et")
    if en["value"] != et["value"] or en["id"] != et["id"]:
        raise ValueError("en and et extracts differ")
    sizes = dict(zip(et["id"], et["size"]))
    if any(n != 1 for d, n in sizes.items() if d not in (COUNTY_DIM, CAT_DIM)):
        raise ValueError(f"unexpected dimensions {sizes}")
    if et["id"][-2:] != [COUNTY_DIM, CAT_DIM]:
        raise ValueError(f"unexpected dimension order {et['id']}")
    year = int(ordered(et, YEAR_DIM)[0])
    counties, cats = ordered(et, COUNTY_DIM), ordered(et, CAT_DIM)
    vals = et["value"]
    data = {c: {k: vals[i * len(cats) + j] for j, k in enumerate(cats)} for i, c in enumerate(counties)}
    lab_et = {k: clean(v) for k, v in et["dimension"][CAT_DIM]["category"]["label"].items()}
    lab_en = {k: clean(v) for k, v in en["dimension"][CAT_DIM]["category"]["label"].items()}
    return year, data, lab_et, lab_en, cats


def county_ids() -> dict[str, str]:
    with (schema.BOUNDARIES_DIR / f"{COUNTY_VERSION}.regions.csv").open(encoding="utf-8") as fh:
        ids = {r["region_id"] for r in csv.DictReader(fh)}
    if len(ids) != 15:
        raise ValueError(f"expected 15 counties in {COUNTY_VERSION}, got {len(ids)}")
    return {rid.removeprefix("EE_00"): rid for rid in ids}


def transform() -> tuple[pd.DataFrame, dict, int]:
    year, data, lab_et, lab_en, cats = table()
    by_label = {lab_et[k]: k for k in cats}
    total, other = by_label[TOTAL], by_label[OTHER]
    raw_et = load("et")["dimension"][CAT_DIM]["category"]["label"]
    listed = [k for k in cats if str(raw_et[k]).startswith("..")]
    top = [k for k in cats if k not in listed and k not in (total, other)]
    if len(listed) != 11 or other != cats[cats.index(listed[0]) - 1]:
        raise ValueError(f"unexpected hierarchy: listed {listed}, other {other}")

    ids = county_ids()
    codes = [c for c in data if c not in SUB_ITEMS | {COUNTRY_CODE, UNKNOWN_COUNTY}]
    if sorted(codes) != sorted(ids):
        raise ValueError(f"counties {sorted(codes)} != catalog {sorted(ids)}")
    for k in cats:
        s = sum(data[c][k] for c in codes) + data[UNKNOWN_COUNTY][k]
        if s != data[COUNTRY_CODE][k]:
            raise ValueError(f"category {lab_et[k]}: counties + unknown {s} != country {data[COUNTRY_CODE][k]}")

    targets = [(COUNTRY_CODE, rid, lv, bv) for rid, lv, bv in COUNTRY_REGIONS]
    targets += [(c, ids[c], "county", COUNTY_VERSION) for c in codes]
    rows, labels, max_residual = [], {}, 0
    for code, rid, lv, bv in targets:
        v = data[code]
        residual = v[other] - sum(v[k] for k in listed)
        if residual < 0:
            raise ValueError(f"{rid}: listed nationalities exceed '{OTHER}'")
        max_residual = max(max_residual, residual)
        items = [(lab_et[k], lab_en[k], v[k]) for k in top[:2] + listed]
        items.append((OTHER_RESIDUAL, OTHER_RESIDUAL, residual))
        items += [(lab_et[k], lab_en[k], v[k]) for k in top[2:]]
        if sum(x for _, _, x in items) != v[total]:
            raise ValueError(f"{rid}: partition does not add up to the total")
        for cat, cat_en, value in items:
            if not value:
                continue
            labels[cat] = cat_en
            rows.append(dict(region_id=rid, level=lv, boundary_version=bv, year=year, layer=LAYER,
                             variable=VARIABLE, category=cat, value=value, share=value / v[total],
                             source_id=SOURCE_ID))
    # Every other region of the levels used is an explicit 'no data' (validate.py: full catalogue coverage).
    covered = {r["region_id"] for r in rows}
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    for _, lv, bv in COUNTRY_REGIONS:
        rows += [dict(region_id=rid, level=lv, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in nuts.loc[nuts["level"] == lv, "region_id"] if rid not in covered]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels}, max_residual


def main() -> int:
    df, labels, max_residual = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions",
          df.groupby("level")["region_id"].nunique().to_dict(), "; categories", df["category"].nunique())
    print("largest residual 'not listed separately':", max_residual)
    return 0


if __name__ == "__main__":
    sys.exit(main())
