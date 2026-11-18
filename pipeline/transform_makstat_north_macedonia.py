"""North Macedonia 2021 Census (MakStat PxWeb JSON-stat extracts) -> common format.

Uses the Republic row (municipality code '0000' / first value) with sex = total and age = total of:
  T1008P21 ethnic affiliation         -> culture/ethnicity
  T1012P21 religious affiliation      -> religion/religion
  T1015P21 mother tongue              -> language/mother_tongue
  T1016P21 language usually spoken in the household (country only) -> language/language_at_home
  T1021P21 citizenship                -> culture/citizenship
  T1059P21 place of birth             -> culture/place_of_birth

`category` = Macedonian label (mk extract); English label = same code in the en extract.
The "... - TOTAL" item is the total. Place of birth: the three sub-items of "born in the Republic of
North Macedonia" (place of usual residence / elsewhere in the same municipality / another
municipality) are a breakdown of it and are excluded. Every partition must add up exactly to the
published total (checked); share = value / total.

North Macedonia has no statistical-region breakdown in these tables, so data are written for the
whole country only: NUTS0 MK, NUTS2 MK00 (same territory). NUTS3 (8 statistical regions) gets
'no data' (see QUESTIONS.md Q15). All other NUTS2024 regions of those levels get 'no data'.

Writes data/processed/severna_makedonija_makstat_census2021.csv and the .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "severna_makedonija/makstat_census2021"
RAW = schema.RAW_DIR / "severna_makedonija" / "makstat_census2021"
OUT = schema.PROCESSED_DIR / "severna_makedonija_makstat_census2021.csv"
LABELS_OUT = schema.PROCESSED_DIR / "severna_makedonija_makstat_census2021.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2021
REGIONS = {"MK": "NUTS0", "MK00": "NUTS2"}
GAP_LEVELS = ("NUTS0", "NUTS2", "NUTS3")
# table -> (layer, variable, English labels of items excluded from the partition)
TABLES = {
    "T1008P21": ("culture", "ethnicity", set()),
    "T1012P21": ("religion", "religion", set()),
    "T1015P21": ("language", "mother_tongue", set()),
    "T1016P21": ("language", "language_at_home", set()),
    "T1021P21": ("culture", "citizenship", set()),
    "T1059P21": ("culture", "place_of_birth", {"Born in the place of usual residence",
                                               "Born elsewhere in the same municipality",
                                               "Born in another municipality"}),
}


def clean(s) -> str:
    return " ".join(str(s).split())


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def muni_dim(js: dict) -> str | None:
    """The municipality dimension: the one whose items are 82 areas starting with the Republic."""
    for d, n in zip(js["id"], js["size"]):
        if n == 82:
            return d
    return None


def cell_values(js: dict) -> tuple[str, dict]:
    """Return (category dimension id, {category code: value}) for the first item of every other
    dimension (Republic, sex total, age total). The category dimension is the only one with > 1 item
    apart from the municipality dimension (absent in the country-only table T1016P21)."""
    ids, sizes = js["id"], js["size"]
    cat_dims = [d for d, n in zip(ids, sizes) if n > 1 and d != muni_dim(js)]
    if len(cat_dims) != 1:
        raise ValueError(f"expected one category dimension, got {cat_dims}")
    cat = cat_dims[0]
    codes = sorted(js["dimension"][cat]["category"]["index"].items(), key=lambda kv: kv[1])
    # Row-major offsets; every non-category dimension at index 0 (first municipality = Republic).
    strides, s = {}, 1
    for d, n in zip(reversed(ids), reversed(sizes)):
        strides[d] = s
        s *= n
    out = {code: js["value"][pos * strides[cat]] for code, pos in codes}
    return cat, out


def first_label(js: dict, dim: str) -> str:
    cat = js["dimension"][dim]["category"]
    code = min(cat["index"], key=cat["index"].get)
    return clean(cat["label"][code])


def read_table(tid: str, labels: dict) -> list[dict]:
    layer, variable, excluded = TABLES[tid]
    en, mk = load(RAW / f"{tid}.en.json"), load(RAW / f"{tid}.mk.json")
    muni = muni_dim(en)
    if (muni is None) != (tid == "T1016P21") or (muni and "Republic" not in first_label(en, muni)):
        raise ValueError(f"{tid}: unexpected municipality dimension")
    cat, vals = cell_values(mk)
    cat_en, vals_en = cell_values(en)
    if vals != vals_en:
        raise ValueError(f"{tid}: en and mk extracts differ")
    lab_mk = mk["dimension"][cat]["category"]["label"]
    lab_en = en["dimension"][cat_en]["category"]["label"]
    items = sorted(en["dimension"][cat_en]["category"]["index"].items(), key=lambda kv: kv[1])
    total_code = items[0][0]
    if "TOTAL" not in lab_en[total_code].upper():
        raise ValueError(f"{tid}: first item is not the total: {lab_en[total_code]}")
    total = int(vals[total_code])
    part = {}
    for code, _ in items[1:]:
        e = clean(lab_en[code])
        if e in excluded:
            continue
        m = clean(lab_mk[code])
        part[m] = int(vals[code] or 0)
        labels.setdefault(variable, {})[m] = e
    if sum(part.values()) != total:
        raise ValueError(f"{tid}: partition {sum(part.values())} != total {total}")
    return [dict(region_id=rid, level=lv, boundary_version=VERSION, year=YEAR, layer=layer,
                 variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
            for rid, lv in REGIONS.items() for c, v in part.items() if v]


def transform() -> tuple[pd.DataFrame, dict]:
    labels: dict = {}
    rows = []
    for tid in TABLES:
        rows += read_table(tid, labels)
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    gaps = []
    for layer, variable, _ in TABLES.values():
        for level in GAP_LEVELS:
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if rid not in REGIONS:
                    gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                     value=None, share=None, source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
