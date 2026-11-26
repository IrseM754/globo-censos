"""Ireland, CSO Population and Migration Estimates by citizenship (table PEA25) -> common format.

Reads   data/raw/eire/cso_pea25/PEA25.json   (download_cso_pea25.py)
Writes  data/processed/eire_cso_pea25.csv

Newest official figures for Ireland's nationality (QUESTIONS.md Q58): the estimated usually resident population in
April of the newest year, whole population (Irish citizens included), the State only (the regions keep the 2021/2022
census figures). Variable citizenship_country, never merged with the Eurostat hub (build_dev_geojson.py gives it the
"__national" key).

Categories exactly as published by the CSO (English, rule 3): Ireland, United Kingdom, the two EU groups and
"All countries excluding Ireland,United Kingdom and EU272020"; "All Countries" is the total. The CSO publishes the
figures in thousands with one decimal: values are stored in persons (x 1000) and the shares are of the sum of the
five published groups (it differs from the published total by rounding only, checked to be <= 0.3 thousand).
Every other NUTS 0 region of the NUTS 2024 catalogue gets 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eire/cso_pea25"
RAW = schema.RAW_DIR / "eire" / "cso_pea25"
OUT = schema.PROCESSED_DIR / "eire_cso_pea25.csv"
TABLE = "PEA25"
LAYER = "culture"
VARIABLE = "citizenship_country"
YEAR_DIM, SEX_DIM, CIT_DIM = "TLIST(A1)", "C02199V02655", "C04004V04762"
BOTH_SEXES, TOTAL = "-", "-"


def cube() -> tuple[int, dict[str, tuple[str, float]]]:
    """(newest year, {citizenship code: (label, thousands)}) for both sexes."""
    d = json.loads((RAW / f"{TABLE}.json").read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    cats = {k: d["dimension"][k]["category"] for k in ids}
    years = cats[YEAR_DIM]["index"]
    year = years[-1]
    want = {YEAR_DIM: year, SEX_DIM: BOTH_SEXES}
    out = {}
    for code in cats[CIT_DIM]["index"]:
        want[CIT_DIM] = code
        flat = 0
        for k, n in zip(ids, size):
            pos = cats[k]["index"].index(want[k]) if k in want else 0
            if k not in want and n != 1:
                raise ValueError(f"unexpected dimension {k}")
            flat = flat * n + pos
        out[code] = (cats[CIT_DIM]["label"][code], float(d["value"][flat]))
    return int(year), out


def transform() -> pd.DataFrame:
    year, cells = cube()
    groups = {code: v for code, v in cells.items() if code != TOTAL}
    total = sum(v for _, v in groups.values())
    if abs(total - cells[TOTAL][1]) > 0.3:
        raise ValueError(f"groups {total} != published total {cells[TOTAL][1]}")
    rows = [dict(region_id="IE", level="NUTS0", boundary_version="NUTS2024", year=year, layer=LAYER,
                 variable=VARIABLE, category=label, value=round(v * 1000), share=v / total, source_id=SOURCE_ID)
            for label, v in groups.values()]
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    others = nuts[(nuts["boundary_version"] == "NUTS2024") & (nuts["level"] == "NUTS0") & (nuts["region_id"] != "IE")]
    rows += [dict(region_id=rid, level="NUTS0", boundary_version="NUTS2024", year=year, layer=LAYER, variable=VARIABLE,
                  category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for rid in others["region_id"]]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()))
    print(d[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
