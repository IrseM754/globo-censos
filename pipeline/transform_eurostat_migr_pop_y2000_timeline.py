"""Eurostat migr_pop1ctz, 1 January 2000, Italy, Portugal, Malta, Hungary, Ireland, Sweden and Slovenia
(download_eurostat_migr_pop_y2000_timeline.py) -> common format, first step of the timeline (QUESTIONS.md Q125).

Reads   data/raw/europa/eurostat_migr_pop1ctz_y2000_timeline/migr_pop1ctz.json
Writes  data/processed/europa_eurostat_migr_pop1ctz_y2000_timeline.csv and the .labels_en.json sidecar

National level only (NUTS 0, NUTS2024), whole population on 1 January 2000, as the other Eurostat sources:
  culture/citizenship_country   Italy and Portugal: same partition as transform_eurostat_migr_pop.py (the
                                reporting country "NAT" + every country + the former countries + the published
                                residuals, here also the "Other European / African / American / Asian / Oceanian
                                countries" rows Eurostat publishes for 2000). Italy adds up exactly to the
                                published TOTAL (checked). Portugal's rows add up to 1 995 persons fewer than its
                                published total (0.02 % of the population; the continents Eurostat publishes are
                                2 short too): the difference is written as the explicit residual
                                "Not published (total minus the published citizenships)" (a difference of two
                                published figures, QUESTIONS.md Q16 = B), only for the countries listed in
                                RESIDUAL_ALLOWED and only below RESIDUAL_LIMIT of the population.
  culture/citizenship_group     Malta: Eurostat publishes for 2000 only the nationals ("Reporting country") and
                                "Foreign country and stateless", which add up exactly to the total (checked).
                                Hungary, Ireland, Sweden, Slovenia (no national source up to 2000 in the project):
                                the same two published groups plus the published "Unknown" row where there is
                                one; they add up exactly to the total (checked). Their single citizenships are
                                not used: with the former countries and the "Other ..." rows they add up to more
                                than the total (overlapping rows), and nothing is picked by hand to make them fit.
A country whose figures do not add up either way fails the transform (nothing is estimated or completed).
Categories = Eurostat's English labels as published; the sidecar repeats them. Every other NUTS 0 region gets
'no data' for the two variables.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_eurostat_migr_pop as base  # noqa: E402

SOURCE_ID = "europa/eurostat_migr_pop1ctz_y2000_timeline"
RAW = schema.RAW_DIR / "europa" / "eurostat_migr_pop1ctz_y2000_timeline" / "migr_pop1ctz.json"
OUT = schema.PROCESSED_DIR / "europa_eurostat_migr_pop1ctz_y2000_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "europa_eurostat_migr_pop1ctz_y2000_timeline.labels_en.json"
YEAR = 2000
DIM = "citizen"
BY_COUNTRY = ("IT", "PT")       # every citizenship published
GROUPS_ONLY = ("MT", "HU", "IE", "SE", "SI")   # the published groups only (see the docstring)
GROUP_CODES = ["NAT", "FOR_STLS", "UNK"]   # UNK only where published and not zero
CONTINENT_REST = ["EUR_OTH", "AFR_OTH", "AME_OTH", "ASI_OTH", "OCE_OTH"]   # "Other ... countries" rows
RESIDUAL = "Not published (total minus the published citizenships)"
RESIDUAL_ALLOWED = {"PT"}
RESIDUAL_LIMIT = 0.001          # share of the population
VARIABLES = {"citizenship_country": BY_COUNTRY, "citizenship_group": GROUPS_ONLY}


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

    rows, sidecar = [], {}
    for variable, countries in VARIABLES.items():
        for geo in countries:
            total = get("TOTAL", geo)
            if variable == "citizenship_country":
                leaves = (["NAT"] + [k for k in labels if len(k) == 2 and k != geo] + base.FORMER + base.RESIDUALS
                          + CONTINENT_REST)
            else:
                leaves = GROUP_CODES
            data = {k: get(k, geo) for k in leaves}
            data = {k: v for k, v in data.items() if v}
            if not total or not data.get("NAT") or any(v != int(v) for v in data.values()):
                raise ValueError(f"{geo}: unexpected figures (total {total})")
            items = {labels[k]: int(v) for k, v in data.items()}
            if len(items) != len(data):
                raise ValueError(f"{geo}: two codes with the same label")
            rest = int(total) - sum(items.values())
            if rest and geo in RESIDUAL_ALLOWED and 0 < rest <= RESIDUAL_LIMIT * total:
                items[RESIDUAL] = rest
            elif rest:
                raise ValueError(f"{geo}: items add up to {sum(items.values())}, published total {total}")
            rows += [dict(region_id=geo, level="NUTS0", boundary_version=base.VERSION, year=YEAR, layer="culture",
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in items.items()]
            sidecar.setdefault(variable, {}).update({c: c for c in items})
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / (base.VERSION + ".regions.csv"), dtype=str, keep_default_na=False)
    rows += [dict(region_id=rid, level="NUTS0", boundary_version=base.VERSION, year=YEAR, layer="culture",
                  variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for variable, countries in VARIABLES.items()
             for rid in nuts.loc[nuts["level"] == "NUTS0", "region_id"] if rid not in countries]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), sidecar


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, sidecar = transform()
    out = args.out_dir / OUT.name
    df.to_csv(out, index=False)
    (args.out_dir / LABELS_OUT.name).write_text(
        json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows")
    print(d.groupby(["variable", "region_id"]).agg(categories=("category", "size"), total=("value", "sum")).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
