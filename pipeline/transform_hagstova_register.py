"""Faroe Islands population register by birth country and citizenship, newest month -> common format.

Reads   data/raw/faroe/hagstova_register/IB01041.json, IB01051.json   (download_hagstova_register.py)
Writes  data/processed/faroe_hagstova_register.csv

Newest official figures for the Faroe Islands (QUESTIONS.md Q58, Q69 = 1): whole country only, so one region, "FO",
at level NUTS0 on the whole-Faroe polygon FOADM2026 (union of the six sýslur, transform_boundaries_faroe_regions.py).
The 2011 census stays on the sýslur (FOSYS2026); "Newest data" draws the Faroe Islands whole in these two modes.

Variables country_of_birth (IB01041) and citizenship_country (IB01051); build_dev_geojson.py gives them the
"__national" keys. Categories: every birth country / citizenship with people, English labels as published by the
English edition of the Statbank (rule 3), the residual "Unknown citizenship" included; the categories are checked to
add up to the published total. Year = year of the month (EXPECTED_MONTH, also written in the web's source label).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "faroe/hagstova_register"
RAW = schema.RAW_DIR / "faroe" / "hagstova_register"
OUT = schema.PROCESSED_DIR / "faroe_hagstova_register.csv"
REGION, LEVEL, BOUNDARY_VERSION = "FO", "NUTS0", "FOADM2026"
# The web source label says "Oct {year}" (web/src/i18n/en.json): update both when a newer month is downloaded.
EXPECTED_MONTH = "2026M10"
# table -> (category dimension, variable)
TABLES = {"IB01041": ("birthplace", "country_of_birth"), "IB01051": ("citizenship", "citizenship_country")}


def read(table: str, dim: str) -> tuple[str, pd.Series]:
    ds = json.loads((RAW / f"{table}.json").read_bytes().decode("utf-8-sig"))
    if ds["id"] != [dim, "sex", "age", "month"] or ds["size"][1:] != [1, 1, 1]:
        raise ValueError(f"{table}: unexpected dimensions {ds['id']} {ds['size']}")
    (month,) = ds["dimension"]["month"]["category"]["index"]
    cat = ds["dimension"][dim]["category"]
    codes = sorted(cat["index"], key=cat["index"].get)
    values = pd.Series([ds["value"][cat["index"][c]] or 0 for c in codes], index=[cat["label"][c] for c in codes],
                       dtype=float)
    total = values.pop(cat["label"]["TOTAL"])
    if values.index.duplicated().any():
        raise ValueError(f"{table}: repeated labels {values.index[values.index.duplicated()].tolist()}")
    if abs(values.sum() - total) > 0.5:
        raise ValueError(f"{table}: categories add up to {values.sum()}, total {total}")
    return month, values[values > 0]


def transform() -> pd.DataFrame:
    rows = []
    for table, (dim, variable) in TABLES.items():
        month, s = read(table, dim)
        if month != EXPECTED_MONTH:
            raise ValueError(f"{table}: month {month}, expected {EXPECTED_MONTH} (update it and the web label)")
        year = int(re.match(r"(\d{4})M\d\d$", month).group(1))
        rows += [dict(region_id=REGION, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=year, layer="culture",
                      variable=variable, category=c, value=v, share=v / s.sum(), source_id=SOURCE_ID)
                 for c, v in s.items()]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    print(OUT, len(df), "rows")
    for var, g in df.groupby("variable"):
        print(var, len(g), "categories;", g.nlargest(4, "share")[["category", "share"]].round(3).values.tolist())
    return 0


if __name__ == "__main__":
    sys.exit(main())
