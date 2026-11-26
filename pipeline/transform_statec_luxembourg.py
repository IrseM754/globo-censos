"""Luxembourg, STATEC population by nationality in detail on 1 January (LUSTAT DF_B1113) -> common format.

Reads   data/raw/luxembourg/statec_lustat/DF_B1113.csv and CL_B1113_POPULATION.xml   (download_statec_luxembourg.py)
Writes  data/processed/luxembourg_statec_lustat.csv and the .labels_en.json sidecar

Newest official figures for Luxembourg's nationality (QUESTIONS.md Q58): whole population, Luxembourgers included,
every nationality as published, Luxembourg as a whole. Variable `citizenship_country` (mode key "__national" in
build_dev_geojson.py, never merged with the Eurostat 2021 census hub, which stays as the variant).

Categories: the leaves of the published hierarchy (codes without children in the code list): "Luxembourg" plus every
nationality under the continents and groups of "Total foreigners", the published residual "Stateless persons and
foreigners with no indication of nationality" and "British overseas" (the only member of "Other nationalities").
Aggregates (total, foreigners: AGGREGATES, continents, EU / other European countries, North / Central / South America) are
not categories. Nil cells ("-") and codes not applicable in the year ("z", e.g. the United Kingdom under the EU
before 2020) are left out. The leaves must add up exactly to the published total (checked), so share = value / total.

Names: `category` = the French name of the code list as published by STATEC (rule 3). English display names from
the English names of the same code list (sidecar), with obvious spelling slips of that list corrected (ENGLISH_FIXES;
the French names confirm the country). Names are never translated from memory.

Luxembourg is one region at every NUTS level (LU = LU00 = LU000, NUTS 2024): the same figures are written for the
NUTS 0, 2 and 3 regions (the same area, nothing is split). Every other region of those levels: explicit 'no data'.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "luxembourg/statec_lustat"
RAW = schema.RAW_DIR / "luxembourg" / "statec_lustat"
DATA = RAW / "DF_B1113.csv"
CODELIST = RAW / "CL_B1113_POPULATION.xml"
OUT = schema.PROCESSED_DIR / "luxembourg_statec_lustat.csv"
LABELS_OUT = schema.PROCESSED_DIR / "luxembourg_statec_lustat.labels_en.json"
LAYER, VARIABLE, VERSION = "culture", "citizenship_country", "NUTS2024"
TOTAL = "L01"
# Totals without children in the code list: "Total foreigners" (SL002, a child of L01) is broken down by the
# top-level continent codes L02-L08, which the code list does not attach to it.
AGGREGATES = {TOTAL, "SL002"}
REGIONS = {"NUTS0": "LU", "NUTS2": "LU00", "NUTS3": "LU000"}
# Spelling slips in the English names of STATEC's code list (display only; `category` keeps the French name).
ENGLISH_FIXES = {
    "United States of Ameria": "United States of America",
    "Pananma": "Panama",
    "Malawa": "Malawi",
    "Danmark": "Denmark",
    "Fidji": "Fiji",
    "Tunesia": "Tunisia",
    "Irak": "Iraq",
    "Jordania": "Jordan",
    "Turkmanistan": "Turkmenistan",
    "Tadjikistan": "Tajikistan",
    "Tchad": "Chad",
    "STATELESS PERSONS AND FOREIGNERS WITH NO INDICATION OF NATIONALITY":
        "Stateless persons and foreigners with no indication of nationality",
}


def codelist() -> dict[str, dict]:
    """code -> {"parent": code or None, "fr": name, "en": name}."""
    text = CODELIST.read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'<structure:Code id="([^"]+)"[^>]*>(.*?)</structure:Code>', text, re.S):
        body = m.group(2)
        parent = re.search(r'<structure:Parent>\s*<Ref id="([^"]+)"', body)
        names = dict(re.findall(r'<common:Name xml:lang="(\w+)">([^<]*)</common:Name>', body))
        out[m.group(1)] = {"parent": parent.group(1) if parent else None,
                           "fr": names["fr"].strip(), "en": names["en"].strip()}
    return out


def leaves() -> tuple[pd.Series, dict[str, str], int, float]:
    """(value by French name, {French: English}, year, published total)."""
    codes = codelist()
    d = pd.read_csv(DATA, dtype={"POPULATION": str, "OBS_STATUS": str})
    (period,) = d["TIME_PERIOD"].unique()
    year = int(str(period)[:4])
    if set(d["POPULATION"]) - set(codes):
        raise ValueError(f"codes missing from the code list: {sorted(set(d['POPULATION']) - set(codes))}")
    values = dict(zip(d["POPULATION"], d["OBS_VALUE"]))
    total = values[TOTAL]
    parents = {c["parent"] for c in codes.values()}
    leaf_codes = [k for k in codes if k not in parents and k not in AGGREGATES and pd.notna(values.get(k)) and values[k] > 0]
    s = pd.Series({codes[k]["fr"]: values[k] for k in leaf_codes})
    if s.index.duplicated().any():
        raise ValueError(f"duplicate category names: {sorted(s.index[s.index.duplicated()])}")
    if abs(s.sum() - total) > 0.5:
        raise ValueError(f"leaves add up to {s.sum()}, published total {total}")
    if abs(s.sum() - values["SL001"] - values["SL002"]) > 0.5:
        raise ValueError("leaves other than Luxembourg do not add up to the published total of foreigners")
    labels = {codes[k]["fr"]: ENGLISH_FIXES.get(codes[k]["en"], codes[k]["en"]) for k in leaf_codes}
    return s, labels, year, total


def transform() -> tuple[pd.DataFrame, dict]:
    s, labels, year, total = leaves()
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts[nuts["boundary_version"] == VERSION]
    rows = []
    for level, rid in REGIONS.items():
        rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                      variable=VARIABLE, category=cat, value=v, share=v / total, source_id=SOURCE_ID)
                 for cat, v in s.items()]
        rows += [dict(region_id=r, level=level, boundary_version=VERSION, year=year, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for r in nuts.loc[nuts["level"] == level, "region_id"] if r != rid]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(d["year"].unique()), "; regions", sorted(d["region_id"].unique()),
          "; categories", d["category"].nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
