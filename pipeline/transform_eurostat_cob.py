"""Eurostat cens_21cob_r3 / cens_21ctz_r3 (Census 2021: population by country of birth / citizenship) -> common format.

Layer culture; variable `country_of_birth` or `citizenship_country`. Partition used (no overlaps):
  NAT (reporting country) + individual countries (2-letter code, except the country itself, which is in NAT)
  + published residuals (*_OTH without EU_OTH, OTH, UNK).
Aggregates (TOTAL, FOR, NEU, EU_OTH, continents...) are excluded. share = value / sum of the partition
(Eurostat figures carry statistical perturbation and do not sum exactly to TOTAL).
Levels: NUTS0/NUTS2/NUTS3 of NUTS 2021 (the classification Eurostat publishes these tables in; GISCO NUTS2021
geometry, codes never recoded); geometry regions without data -> 'no data'.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

DATASET = sys.argv[1] if len(sys.argv) > 1 else "cens_21cob_r3"  # cens_21cob_r3 | cens_21ctz_r3
_BASE_RES = ["EUR_OTH", "AFR_OTH", "AME_N_OTH", "AME_X_N_OTH", "ASI_OTH", "OCE_OTH"]
CFG = {
    "cens_21cob_r3": ("c_birth", "country_of_birth", _BASE_RES + ["OTH", "UNK"]),
    "cens_21ctz_r3": ("citizen", "citizenship_country", _BASE_RES + ["RNC", "STLS", "UNK"]),
}
DIM, VARIABLE, RESIDUALS = CFG[DATASET]
SOURCE_ID = "europa/eurostat_" + DATASET
VERSION = "NUTS2021"  # the classification of the cens_21*_r3 tables (R1): codes used as published, never recoded
LEVELS = ("NUTS0", "NUTS2", "NUTS3")


def transform() -> pd.DataFrame:
    path = schema.RAW_DIR / "europa" / ("eurostat_" + DATASET) / (DATASET + ".json")
    d = json.loads(path.read_text(encoding="utf-8"))
    dims, size = d["id"], d["size"]
    cat = {k: d["dimension"][k]["category"] for k in dims}
    labels = cat[DIM]["label"]
    cb_idx, geo_idx = cat[DIM]["index"], cat["geo"]["index"]
    year = int(next(iter(cat["time"]["index"])))
    for k in ("freq", "sex", "age", "unit", "time"):
        assert size[dims.index(k)] == 1, (k, size)
    assert dims.index(DIM) < dims.index("geo")
    n_geo = size[dims.index("geo")]
    vals = d["value"]

    def get(cb: str, geo: str):
        return vals.get(str(cb_idx[cb] * n_geo + geo_idx[geo]))

    leaves = ["NAT"] + [k for k in labels if len(k) == 2] + RESIDUALS
    regions = pd.read_csv(schema.BOUNDARIES_DIR / (VERSION + ".regions.csv"), dtype=str)
    regions = regions[regions["level"].isin(LEVELS)]
    rows = []
    for rid, lvl in zip(regions["region_id"], regions["level"]):
        base = dict(region_id=rid, level=lvl, boundary_version=VERSION, year=year, layer="culture",
                    variable=VARIABLE, source_id=SOURCE_ID)
        data = {}
        if rid in geo_idx:
            for cb in leaves:
                if len(cb) == 2 and cb == rid[:2]:
                    continue  # the reporting country itself goes in NAT
                v = get(cb, rid)
                if v is not None:
                    data[cb] = v
        tot = sum(data.values())
        if tot <= 0:
            rows.append({**base, "category": schema.NO_DATA_CATEGORY, "value": None, "share": None})
            continue
        for cb, v in data.items():
            if v:
                rows.append({**base, "category": labels[cb], "value": v, "share": v / tot})
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    out = schema.PROCESSED_DIR / ("europa_eurostat_" + DATASET + ".parquet")
    df.to_parquet(out, index=False)
    nd = df[df["category"] == schema.NO_DATA_CATEGORY].groupby("level").size()
    print(out, len(df), "rows; no data by level:", nd.to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
