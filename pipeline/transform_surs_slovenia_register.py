"""Slovenia population by country of citizenship (SURS SiStat 05E1008S, 1 January of the latest year, Central
Population Register) -> common format.

Reads   data/raw/eslovenia/surs_register/05E1008S.{en,sl}.json   (download_surs_register.py)
Writes  data/processed/slovenija_surs_register.csv and the .labels_en.json sidecar

QUESTIONS.md Q48: the newest official figure wins where it is published. This table is published for the whole
country only, so it is used for NUTS 0 SI alone (the statistical regions keep the Eurostat Census 2021 hub figures;
a register figure is never spread over smaller units). Citizenship by country is also published by the Eurostat hub
(NUTS 2021), so build_dev_geojson.py gives it the "__national" suffix (own mode, never merged).

Categories: `category` = Slovenian label as published; English label of the same code from the English extract
(SURS's own English edition) -> sidecar. The total (code 0000) and the continent subtotals (codes 1000-6000) are not
categories; the countries must add up exactly to the total and each continent to its countries (checked).
Countries with 0 people are dropped. Shares = value / published total. Every other NUTS 0 region of the NUTS 2024
catalogue gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eslovenia/surs_register"
RAW = schema.RAW_DIR / "eslovenia" / "surs_register"
TABLE = "05E1008S"
OUT = schema.PROCESSED_DIR / "slovenija_surs_register.csv"
LABELS_OUT = schema.PROCESSED_DIR / "slovenija_surs_register.labels_en.json"
LAYER, VARIABLE = "culture", "citizenship_country"
CAT_DIM, YEAR_DIM = "DRŽAVA DRŽAVLJANSTVA", "LETO"
TOTAL = "0000"
CONTINENTS = {"1000", "2000", "3000", "4000", "5000", "6000"}
REGION = ("SI", "NUTS0", "NUTS2024")


def load(lang: str) -> dict:
    return json.loads((RAW / f"{TABLE}.{lang}.json").read_text(encoding="utf-8-sig"))


def table() -> tuple[int, list[tuple[str, int]], dict[str, str], dict[str, str]]:
    """(year, [(code, value)] in published order, Slovenian labels, English labels)."""
    en, sl = load("en"), load("sl")
    if en["value"] != sl["value"] or en["id"] != sl["id"]:
        raise ValueError("en and sl extracts differ")
    sizes = dict(zip(sl["id"], sl["size"]))
    if any(n != 1 for d, n in sizes.items() if d != CAT_DIM):
        raise ValueError(f"unexpected dimensions {sizes}")
    idx = sl["dimension"][CAT_DIM]["category"]["index"]
    codes = sorted(idx, key=idx.get)
    year = int(next(iter(sl["dimension"][YEAR_DIM]["category"]["index"])))
    lab_sl = {k: " ".join(v.split()) for k, v in sl["dimension"][CAT_DIM]["category"]["label"].items()}
    lab_en = {k: " ".join(v.split()) for k, v in en["dimension"][CAT_DIM]["category"]["label"].items()}
    return year, [(c, sl["value"][idx[c]]) for c in codes], lab_sl, lab_en


def transform() -> tuple[pd.DataFrame, dict]:
    year, items, lab_sl, lab_en = table()
    vals = dict(items)
    total = vals[TOTAL]
    countries, continent, by_continent = [], None, {}
    for code, value in items:
        if code == TOTAL:
            continue
        if code in CONTINENTS:
            continent = code
            by_continent[code] = 0
            continue
        if continent is None:
            raise ValueError(f"country {code} before any continent subtotal")
        by_continent[continent] += value or 0
        countries.append((code, value or 0))
    for c, s in by_continent.items():
        if s != vals[c]:
            raise ValueError(f"continent {lab_en[c]}: countries {s} != subtotal {vals[c]}")
    if sum(v for _, v in countries) != total:
        raise ValueError("countries do not add up to the total")
    rid, lvl, bv = REGION
    rows, labels = [], {}
    for code, value in countries:
        if not value:
            continue
        labels[lab_sl[code]] = lab_en[code]
        rows.append(dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                         category=lab_sl[code], value=value, share=value / total, source_id=SOURCE_ID))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rows += [dict(region_id=r, level=lvl, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                  category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for r in nuts.loc[nuts["level"] == lvl, "region_id"] if r != rid]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; categories", d["category"].nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
