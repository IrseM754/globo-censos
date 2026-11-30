"""Iceland, Statistics Iceland population by religious and life stance organisation (1 January) -> common format.

Reads   data/raw/island/hagstofa_religion/MAN10001.json   (download_hagstofa_iceland_religion.py)
Writes  data/processed/island_hagstofa_religion.csv

Newest official figure for religion in Iceland (QUESTIONS.md Q58): registration in religious and life stance
organisations (National Registry), whole country only. Organisation names as published in Statistics Iceland's
English edition (rule 3), including "Other and not specified" and "No religious organisation" as published. Every
organisation is a leaf (checked: they add up exactly to the published total). Written for Iceland (NUTS 0) and its
single NUTS 2 region IS00 (same territory); every other NUTS 0 / NUTS 2 region gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "island/hagstofa_religion"
RAW = schema.RAW_DIR / "island" / "hagstofa_religion" / "MAN10001.json"
OUT = schema.PROCESSED_DIR / "island_hagstofa_religion.csv"


def transform() -> pd.DataFrame:
    j = json.loads(RAW.read_text(encoding="utf-8"))
    dims = j["id"]
    year_dim, org_dim = dims[0], dims[1]
    (year,) = j["dimension"][year_dim]["category"]["index"]
    orgs = list(j["dimension"][org_dim]["category"]["index"])
    labels = j["dimension"][org_dim]["category"]["label"]
    if j["size"] != [1, len(orgs), 1]:
        raise ValueError(f"unexpected cube size {j['size']}")
    values = dict(zip(orgs, j["value"]))
    (total,) = [o for o in orgs if labels[o].strip().lower() == "total"]
    leaves = {labels[o].strip(): float(values[o] or 0) for o in orgs if o != total}
    if abs(sum(leaves.values()) - values[total]) > 0.5:
        raise ValueError(f"organisations add up to {sum(leaves.values())}, total {values[total]}")
    tot = float(values[total])
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts[nuts["boundary_version"] == "NUTS2024"]
    rows = []
    for level, rid in (("NUTS0", "IS"), ("NUTS2", "IS00")):
        rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=int(year), layer="religion",
                      variable="religion", category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                 for c, v in leaves.items() if v > 0]
        rows += [dict(region_id=r, level=level, boundary_version="NUTS2024", year=int(year), layer="religion",
                      variable="religion", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID)
                 for r in nuts.loc[nuts["level"] == level, "region_id"] if r != rid]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), ";", d["category"].nunique(), "organisations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
