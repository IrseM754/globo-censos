"""Eurostat migr_pop3ctb, 1 January 2000, Slovenia (download_eurostat_migr_pop_y2000_timeline.py) -> common format,
first step of the timeline (QUESTIONS.md Q125).

Reads   data/raw/europa/eurostat_migr_pop3ctb_y2000_timeline/migr_pop3ctb.json
Writes  data/processed/europa_eurostat_migr_pop3ctb_y2000_timeline.csv and the .labels_en.json sidecar

National level only (NUTS 0, NUTS2024), whole population on 1 January 2000:
  culture/country_of_birth   same partition as transform_eurostat_migr_pop.py for this dataset (every country,
                             the reporting country under its own name + the former countries + the published
                             residuals) and the "Other European / African / American / Asian / Oceanian
                             countries" rows Eurostat publishes for 2000. A country must add up exactly to the
                             published TOTAL; for the countries listed in RESIDUAL_ALLOWED a difference below
                             RESIDUAL_LIMIT of the population is written as the explicit residual
                             "Not published (total minus the published countries of birth)" (a difference of two
                             published figures, QUESTIONS.md Q16 = B; same rule as Portugal's citizenships in
                             transform_eurostat_migr_pop_y2000_timeline.py). Slovenia: 488 persons (0.02 %).
Only Slovenia: it has no country-of-birth figure up to 2000 from its own office in the project. Checked and not
used (2026-12-03): Denmark (DST table BEF5 is used), Estonia, Finland, France 1999, Iceland, the Netherlands, Norway,
Sweden and the United Kingdom publish a part of the countries only (differences of 0.4 % to 4 % of the population);
Ireland only natives / foreign-born; every other country only the total.
Categories = Eurostat's English labels as published; the sidecar repeats them. Every other NUTS 0 region gets
'no data'.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
import transform_eurostat_migr_pop as base  # noqa: E402

SOURCE_ID = "europa/eurostat_migr_pop3ctb_y2000_timeline"
STEM = "europa_eurostat_migr_pop3ctb_y2000_timeline"
RAW = schema.RAW_DIR / "europa" / "eurostat_migr_pop3ctb_y2000_timeline" / "migr_pop3ctb.json"
YEAR = 2000
DIM, LAYER, VARIABLE = "c_birth", "culture", "country_of_birth"
COUNTRIES = ("SI",)
CONTINENT_REST = ["EUR_OTH", "AFR_OTH", "AME_OTH", "ASI_OTH", "OCE_OTH"]   # "Other ... countries" rows
RESIDUAL = "Not published (total minus the published countries of birth)"
RESIDUAL_ALLOWED = {"SI"}
RESIDUAL_LIMIT = 0.001          # share of the population


def have_raw() -> bool:
    return RAW.is_file()


def transform() -> tuple[pd.DataFrame, dict]:
    d = json.loads(RAW.read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    cat = {k: d["dimension"][k]["category"] for k in ids}
    for k in ids:
        if k not in (DIM, "geo") and size[ids.index(k)] != 1:
            raise ValueError(f"unexpected dimension {k}: {size}")
    if [int(y) for y in cat["time"]["index"]] != [YEAR]:
        raise ValueError(f"unexpected years {list(cat['time']['index'])}")
    labels, cidx, gidx = cat[DIM]["label"], cat[DIM]["index"], cat["geo"]["index"]
    stride = {k: 1 for k in ids}
    for i in range(len(ids) - 2, -1, -1):
        stride[ids[i]] = stride[ids[i + 1]] * size[i + 1]
    vals = d["value"]

    def get(code: str, geo: str):
        return vals.get(str(cidx[code] * stride[DIM] + gidx[geo] * stride["geo"])) if code in cidx else None

    parts = tl.Partitions(SOURCE_ID)
    sidecar: dict[str, str] = {}
    for geo in COUNTRIES:
        total = get("TOTAL", geo)
        # the reporting country is published under its own code in this dataset in 2000 ("NAT" is empty)
        leaves = ["NAT"] + [k for k in labels if len(k) == 2] + base.FORMER + base.RESIDUALS + CONTINENT_REST
        data = {k: get(k, geo) for k in leaves}
        data = {k: v for k, v in data.items() if v}
        if not total or "NAT" in data or not data.get(geo) or any(v != int(v) for v in data.values()):
            raise ValueError(f"{geo}: unexpected figures (total {total})")
        items = {labels[k]: int(v) for k, v in data.items()}
        if len(items) != len(data):
            raise ValueError(f"{geo}: two codes with the same label")
        rest = int(total) - sum(items.values())
        if rest and geo in RESIDUAL_ALLOWED and 0 < rest <= RESIDUAL_LIMIT * total:
            items[RESIDUAL] = rest
        parts.add(geo, "NUTS0", base.VERSION, YEAR, LAYER, VARIABLE, int(total), items, where=geo)
        sidecar.update({c: c for c in items})
    return parts.frame(), {VARIABLE: sidecar}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, sidecar = transform()
    tl.write(df, sidecar, STEM, out_dir=args.out_dir)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(d.groupby("region_id").agg(categories=("category", "size"), total=("value", "sum")).to_string())
    print(d.nlargest(8, "value")[["region_id", "category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
