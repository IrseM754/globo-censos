"""Iceland, Statistics Iceland population by religious and life stance organisation, older years
(download_hagstofa_iceland_religion_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84, Q125).

Reads   data/raw/island/hagstofa_religion_timeline/MAN10001.json
Writes  data/processed/island_hagstofa_religion_timeline.csv and the .labels_en.json sidecar

Same variable, regions and rules as the newest year (transform_hagstofa_iceland_religion.py): religion/religion =
registration in religious and life stance organisations (National Registry) at 1 January of each year, whole
country only, written for Iceland (NUTS 0) and its single NUTS 2 region IS00 (same territory). Organisation names
as published in Statistics Iceland's English edition, including "Other and not specified" and "No religious
organisation". The organisations of each year must add up exactly to the published total. 1 January 2000 is the
first position of the timeline (Q125).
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

SOURCE_ID = "island/hagstofa_religion_timeline"
STEM = "island_hagstofa_religion_timeline"
RAW = schema.RAW_DIR / "island" / "hagstofa_religion_timeline" / "MAN10001.json"
LAYER = VARIABLE = "religion"
REGIONS = (("NUTS0", "IS"), ("NUTS2", "IS00"))


def have_raw() -> bool:
    return RAW.is_file()


def transform() -> tuple[pd.DataFrame, dict]:
    j = json.loads(RAW.read_text(encoding="utf-8"))
    year_dim, org_dim, item_dim = j["id"]
    years = list(j["dimension"][year_dim]["category"]["index"])
    orgs = list(j["dimension"][org_dim]["category"]["index"])
    names = {o: n.strip() for o, n in j["dimension"][org_dim]["category"]["label"].items()}
    if j["size"] != [len(years), len(orgs), 1]:
        raise ValueError(f"unexpected cube size {j['size']}")
    (total_code,) = [o for o in orgs if names[o].lower() == "total"]
    if len(set(names.values())) != len(names):
        raise ValueError("two organisations with the same name")
    parts = tl.Partitions(SOURCE_ID)
    labels: dict[str, str] = {}
    for yi, year in enumerate(years):
        cells = dict(zip(orgs, j["value"][yi * len(orgs):(yi + 1) * len(orgs)]))
        if any(v is not None and v != int(v) for v in cells.values()):
            raise ValueError(f"{year}: non-integer cells")
        values = {names[o]: int(v or 0) for o, v in cells.items() if o != total_code}
        for level, rid in REGIONS:
            parts.add(rid, level, "NUTS2024", int(year), LAYER, VARIABLE, int(cells[total_code]), values,
                      where=f"MAN10001 {year}")
        labels.update({c: c for c, v in values.items() if v})
    return parts.frame(), {VARIABLE: labels}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    d = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["level"] == "NUTS0")]
    print(d.groupby("year").agg(organisations=("category", "size"), total=("value", "sum")).to_string())
    print(d[d["year"] == 2000].nlargest(6, "value")[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
