"""Turkey (Eastern Thrace only) population by place of birth status (TurkStat ADNKS register) -> common format.

File: see data/raw/turkey/tuik_adnks_t4/SOURCE.md (JSON-stat answer of the TurkStat data browser for dataflow
DF_ADNKS_T4, English edition, every province and year).

Mode (rule 3: categories as published, gaps never estimated):
  - culture/place_of_birth   "Born in the province of residence", "Born in a different province", "Born abroad",
                             "Birthplace unknown" (the published counts; the "(%)" rows, the "Population ratio
                             (%)" indicator and "Total" are left out)
The four counts must add up exactly to the published total of each province (checked). Shares are over that
total. Year = the latest year of the table.

Geography (CLAUDE.md, "Cobertura geográfica"): only Eastern Thrace, i.e. the provinces Tekirdağ, Edirne and
Kırklareli = NUTS2024 NUTS 3 TR211, TR212, TR213 (TurkStat's own province codes are the NUTS codes). Istanbul
(TR100) is published only for the whole province (Asian side included), so it gets "no data", as every other
NUTS 3 region. No NUTS 0/NUTS 2 rows: the Turkey total covers the whole country and TR21 would be a sum made here.

Labels are already English (TurkStat's English edition), so `category` = the published label.

Writes data/processed/turkey_tuik_adnks.csv.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "turkey" / "tuik_adnks_t4"
OUT = schema.PROCESSED_DIR / "turkey_tuik_adnks.csv"
SOURCE_ID = "turkey/tuik_adnks_t4"
LAYER, VARIABLE = "culture", "place_of_birth"
VERSION, LEVEL = "NUTS2024", "NUTS3"
THRACE = ("TR211", "TR212", "TR213")   # Tekirdağ, Edirne, Kırklareli
UNIT_DIM, CAT_DIM, IND_DIM, TIME_DIM = "IKAMET_YERI", "DOGUM_YERI_DURUM", "ADNKS_GOSTERGE", "TIME_PERIOD"
COUNT_INDICATOR = "NUFUS"   # "Population" (the other one is "Population ratio (%)")
TOTAL = "_T"


def codes(ds: dict, dim: str) -> list[str]:
    idx = ds["dimension"][dim]["category"]["index"]
    return list(idx) if isinstance(idx, list) else sorted(idx, key=idx.get)


def label(ds: dict, dim: str, code: str) -> str:
    return " ".join(ds["dimension"][dim]["category"]["label"][code].split())


def value(ds: dict, coords: dict) -> float | None:
    i = 0
    for dim, n in zip(ds["id"], ds["size"]):
        pos = codes(ds, dim).index(coords[dim]) if dim in coords else 0
        if dim not in coords and n != 1:
            raise ValueError(f"dimension {dim} not fixed")
        i = i * n + pos
    v = ds["value"][i] if isinstance(ds["value"], list) else ds["value"].get(str(i))
    return None if v in (None, "") else float(v)


def transform(ds: dict) -> tuple[pd.DataFrame, int]:
    year = max(codes(ds, TIME_DIM), key=int)
    cats = [c for c in codes(ds, CAT_DIM) if c != TOTAL and "(%)" not in label(ds, CAT_DIM, c)]
    if [label(ds, CAT_DIM, c) for c in cats] != ["Born in the province of residence", "Born in a different province",
                                                  "Born abroad", "Birthplace unknown"]:
        raise ValueError(f"unexpected categories {[label(ds, CAT_DIM, c) for c in cats]}")
    if label(ds, IND_DIM, COUNT_INDICATOR) != "Population":
        raise ValueError("unexpected indicator")
    fixed = {IND_DIM: COUNT_INDICATOR, TIME_DIM: year}
    rows = []
    for rid in THRACE:
        if rid not in codes(ds, UNIT_DIM):
            raise ValueError(f"{rid} missing from the table")
        total = value(ds, {**fixed, UNIT_DIM: rid, CAT_DIM: TOTAL})
        items = [(label(ds, CAT_DIM, c), value(ds, {**fixed, UNIT_DIM: rid, CAT_DIM: c})) for c in cats]
        if total is None or total <= 0 or any(v is None for _, v in items):
            raise ValueError(f"{rid}: missing cells")
        if sum(v for _, v in items) != total:
            raise ValueError(f"{rid}: categories add up to {sum(v for _, v in items)}, total {total}")
        rows += [dict(region_id=rid, level=LEVEL, boundary_version=VERSION, year=int(year), layer=LAYER,
                      variable=VARIABLE, category=name, value=v, share=v / total, source_id=SOURCE_ID)
                 for name, v in items if v > 0]
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str)
    have = {r["region_id"] for r in rows}
    gaps = [dict(region_id=rid, level=LEVEL, boundary_version=VERSION, year=int(year), layer=LAYER,
                 variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for rid in reg.loc[reg["level"] == LEVEL, "region_id"] if rid not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), int(year)


def main() -> int:
    f = RAW / "DF_ADNKS_T4.data.json"
    if not f.is_file():
        print(f"Missing extract in {RAW}; run pipeline/download_tuik_turkey.py first")
        return 1
    df, year = transform(json.loads(f.read_bytes().decode("utf-8-sig")))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(f"Eastern Thrace {year}: {d.groupby('region_id')['value'].sum().to_dict()}")
    print(f"Saved: {OUT} ({len(df)} rows, {len(d)} data rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
