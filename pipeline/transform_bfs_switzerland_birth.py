"""Swiss STATPOP (FSO), permanent resident population by canton and country of birth -> common format.

Reads   data/raw/switzerland/bfs_statpop_birth/birth.json   (download_bfs_switzerland_birth.py)
Writes  data/processed/switzerland_bfs_statpop_birth.csv and the .labels_en.json sidecar

Newest official figures by country of birth (QUESTIONS.md Q58): permanent resident population on 31 December of the
table's year (register, full count), citizenship, sex and marital status = totals.
  culture/country_of_birth   one category per country of birth as the FSO labels it in the API's English edition
                             (Switzerland, each country, "Not attributable according to current borders",
                             "No indication"); the categories must add up exactly to the published "Country of
                             birth - total" of the region (checked); zeros are not written.
Geography: the row "Switzerland" -> NUTS 0 CH; the 26 cantons -> NUTS 3 (NUTS 2024) by name, every canton matched
one to one; NUTS 2 (the seven Grossregionen) = exact sums of their cantons (codes CHxx of the canton codes CHxxy).
The canton row "No indication" must be empty; the cantons are checked to add up to Switzerland, category by category.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

RAW = schema.RAW_DIR / "switzerland" / "bfs_statpop_birth" / "birth.json"
SOURCE_ID = "switzerland/bfs_statpop_birth"
STEM = "switzerland_bfs_statpop_birth"
VERSION = "NUTS2024"
LAYER, VARIABLE = "culture", "country_of_birth"
TOTAL, SWITZERLAND, NO_CANTON = "-99999", "8100", "-9"


def have_raw() -> bool:
    return RAW.is_file()


def read() -> tuple[int, dict[str, str], dict[str, str], dict[tuple[str, str], int]]:
    """(year, canton code -> label, country code -> label, {(canton code, country code): persons})."""
    js = json.loads(RAW.read_text(encoding="utf-8"))
    ids, sizes = js["id"], js["size"]
    cat = {d: js["dimension"][d]["category"] for d in ids}
    order = {d: sorted(cat[d]["index"], key=cat[d]["index"].get) for d in ids}
    for d in ids:
        if d not in ("Kanton", "Geburtsstaat") and len(order[d]) != 1:
            raise ValueError(f"unexpected dimension {d}: {order[d]}")
    if any(order[d] != [TOTAL] for d in ("Staatsangehörigkeit", "Geschlecht", "Zivilstand"))             or order["Bevölkerungstyp"] != ["1"]:
        raise ValueError("the extract is not permanent residents, every citizenship, sex and marital status")
    values = {}
    for combo, v in zip(itertools.product(*(order[d] for d in ids)), js["value"], strict=True):
        key = dict(zip(ids, combo))
        values[key["Kanton"], key["Geburtsstaat"]] = int(v or 0)
    return int(order["Jahr"][0]), cat["Kanton"]["label"], cat["Geburtsstaat"]["label"], values


def transform() -> tuple[pd.DataFrame, dict]:
    year, cantons, countries, values = read()
    reg = tl.regions(VERSION)
    nuts3 = reg[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("CH")]
    by_name = dict(zip(nuts3["name"], nuts3["region_id"]))
    leaves = [c for c in countries if c != TOTAL]
    if len({countries[c] for c in leaves}) != len(leaves):
        raise ValueError("two countries of birth with the same label")
    if any(values[NO_CANTON, c] for c in countries):
        raise ValueError("persons without canton: not handled")
    codes = {k: by_name.get(label) for k, label in cantons.items() if k not in (SWITZERLAND, NO_CANTON)}
    if None in codes.values() or sorted(codes.values()) != sorted(by_name.values()):
        raise ValueError(f"cantons not matched one to one with NUTS 3: {codes}")
    for c in countries:
        if sum(values[k, c] for k in codes) != values[SWITZERLAND, c]:
            raise ValueError(f"{countries[c]}: the cantons do not add up to Switzerland")

    parts = tl.Partitions(SOURCE_ID)

    def add(region: str, level: str, rows: list[str]) -> None:
        items = {countries[c]: sum(values[k, c] for k in rows) for c in leaves}
        parts.add(region, level, VERSION, year, LAYER, VARIABLE, sum(values[k, TOTAL] for k in rows), items,
                  where=region)

    add("CH", "NUTS0", [SWITZERLAND])
    for k, code in codes.items():
        add(code, "NUTS3", [k])
    for nuts2 in sorted({code[:4] for code in codes.values()}):
        add(nuts2, "NUTS2", [k for k, code in codes.items() if code[:4] == nuts2])
    df = parts.frame()
    used = sorted(set(df.loc[df["category"] != schema.NO_DATA_CATEGORY, "category"]))
    return df, {VARIABLE: {c: c for c in used}}


def main() -> int:
    df, labels = transform()
    tl.write(df, labels, STEM)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(d.groupby(["level", "year"]).agg(regions=("region_id", "nunique"), total=("value", "sum")).to_string())
    print(d[d["region_id"] == "CH"].nlargest(8, "value")[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
