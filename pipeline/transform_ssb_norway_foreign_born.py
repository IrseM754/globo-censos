"""Norway, foreign-born population by country of birth at 1 January (SSB table 05185) -> common format
(QUESTIONS.md Q71 = 1).

Reads   data/raw/norge/ssb_05185/  (download_ssb_norway_foreign_born.py)
Writes  data/processed/norge_ssb_05185.csv and the .labels_en.json sidecar

The newest official country of birth for Norway, but only for the foreign-born and only for the whole country:
variable `foreign_born_country_of_birth` ("foreign-born only", like the foreign-residents registers of Q58.3), base =
the foreign-born; persons born in Norway are not in the table and are never derived from another one. A variant of
the country-of-birth mode at the country level; the 2021 census stays the main variable. Categories = the country
names of SSB's English edition, as published; countries with 0 persons are left out. Checked: the countries add up
exactly to the published total. Every other NUTS 0 region of the catalogue gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "norge/ssb_05185"
RAW = schema.RAW_DIR / "norge" / "ssb_05185"
OUT = schema.PROCESSED_DIR / "norge_ssb_05185.csv"
LABELS_OUT = schema.PROCESSED_DIR / "norge_ssb_05185.labels_en.json"
VARIABLE = "foreign_born_country_of_birth"
BOUNDARY = "NUTS2024"


def load(name: str) -> dict:
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))


def transform() -> pd.DataFrame:
    d, t = load("05185"), load("05185_total")
    if d["id"][0] != "Landbakgrunn" or any(s != 1 for s in d["size"][1:]):
        raise ValueError(f"unexpected dimensions {d['id']} {d['size']}")
    year = int(next(iter(d["dimension"]["Tid"]["category"]["index"])))
    cat = d["dimension"]["Landbakgrunn"]["category"]
    counts = {cat["label"][k]: d["value"][i] for k, i in cat["index"].items()}
    total = t["value"][0]
    if sum(v or 0 for v in counts.values()) != total:
        raise ValueError(f"countries add up to {sum(v or 0 for v in counts.values())}, published total {total}")
    rows = [dict(region_id="NO", level="NUTS0", boundary_version=BOUNDARY, year=year, layer="culture",
                 variable=VARIABLE, category=c, value=float(v), share=v / total, source_id=SOURCE_ID)
            for c, v in counts.items() if v]
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rows += [dict(region_id=rid, level="NUTS0", boundary_version=BOUNDARY, year=year, layer="culture",
                  variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for rid in nuts.loc[nuts["level"] == "NUTS0", "region_id"] if rid != "NO"]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    LABELS_OUT.write_text(json.dumps({VARIABLE: {c: c for c in sorted(d["category"])}}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    print(OUT, len(d), "countries; year", sorted(df["year"].unique()), "; total", int(d["value"].sum()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
