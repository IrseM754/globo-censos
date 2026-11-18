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

The Republic row is written to NUTS0 MK and NUTS2 MK00 (same territory). The tables have no
statistical-region breakdown, so NUTS3 (8 statistical regions) is aggregated from the 80
municipalities (QUESTIONS.md Q15 = C): each municipality is matched to its LAU 2024 unit by its
Macedonian name (exact match required, all 80 must match) and the LAU unit to its NUTS3 region with
Eurostat's official LAU 2024 -> NUTS 2024 table (data/boundaries/LAU2024.nuts2024.csv); published
counts are summed exactly. The "City of Skopje" row is an aggregate of 10 municipalities and is not
used. Checks: every category summed over the 80 municipalities equals the Republic value, and every
region partition adds up to its total. The country-only table T1016P21 leaves NUTS3 as 'no data'.
All other NUTS2024 regions of those levels get 'no data'.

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
LAU_CATALOG = schema.BOUNDARIES_DIR / "LAU2024.regions.csv"
LAU_NUTS = schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv"
NON_MUNICIPAL = {"Република Северна Македонија", "Град Скопје"}  # Republic, City of Skopje (aggregates)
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


def cell_values(js: dict, muni_pos: int = 0) -> tuple[str, dict]:
    """Return (category dimension id, {category code: value}) for municipality item `muni_pos`
    (0 = Republic) and the first item of every other dimension (sex total, age total). The category
    dimension is the only one with > 1 item apart from the municipality dimension (absent in the
    country-only table T1016P21)."""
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
    muni = muni_dim(js)
    base = muni_pos * strides[muni] if muni else 0
    out = {code: js["value"][base + pos * strides[cat]] for code, pos in codes}
    return cat, out


def first_label(js: dict, dim: str) -> str:
    cat = js["dimension"][dim]["category"]
    code = min(cat["index"], key=cat["index"].get)
    return clean(cat["label"][code])


def municipality_nuts3() -> dict[str, str]:
    """{Macedonian LAU name: NUTS3 code} for North Macedonia's 80 LAU 2024 units."""
    cat = pd.read_csv(LAU_CATALOG, dtype=str, keep_default_na=False)
    corr = pd.read_csv(LAU_NUTS, dtype=str).set_index("lau_id")["nuts3"]
    mk_cat = cat[cat["country"] == "MK"]
    out = {clean(n): corr[rid] for n, rid in zip(mk_cat["name"], mk_cat["region_id"])}
    if len(out) != 80:
        raise ValueError(f"expected 80 North Macedonian LAU, got {len(out)}")
    return out


def nuts3_partitions(js: dict, codes: list[str], republic: dict, muni_to_nuts3: dict) -> dict:
    """{NUTS3: {category code: summed value}} from the municipality items of a JSON-stat extract."""
    muni = muni_dim(js)
    mcat = js["dimension"][muni]["category"]
    out: dict[str, dict] = {}
    seen = set()
    for code, pos in sorted(mcat["index"].items(), key=lambda kv: kv[1]):
        name = clean(mcat["label"][code])
        if name in NON_MUNICIPAL:
            continue
        if name not in muni_to_nuts3:
            raise ValueError(f"municipality without LAU match: {name}")
        seen.add(name)
        _, vals = cell_values(js, pos)
        acc = out.setdefault(muni_to_nuts3[name], {})
        for c in codes:
            acc[c] = acc.get(c, 0) + int(vals[c] or 0)
    if seen != set(muni_to_nuts3):
        raise ValueError(f"LAU without municipality data: {sorted(set(muni_to_nuts3) - seen)}")
    for c in codes:
        if sum(r[c] for r in out.values()) != int(republic[c] or 0):
            raise ValueError(f"category {c}: municipalities do not add up to the Republic value")
    return out


def read_table(tid: str, labels: dict, muni_to_nuts3: dict | None = None) -> list[dict]:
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
    rows = [dict(region_id=rid, level=lv, boundary_version=VERSION, year=YEAR, layer=layer,
                 variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
            for rid, lv in REGIONS.items() for c, v in part.items() if v]
    if muni is None or muni_to_nuts3 is None:
        return rows
    kept = [code for code, _ in items[1:] if clean(lab_en[code]) not in excluded]
    regions = nuts3_partitions(mk, [total_code] + kept, vals, muni_to_nuts3)
    for nuts3, acc in sorted(regions.items()):
        r_total = acc[total_code]
        if sum(acc[c] for c in kept) != r_total:
            raise ValueError(f"{tid} {nuts3}: partition != total {r_total}")
        rows += [dict(region_id=nuts3, level="NUTS3", boundary_version=VERSION, year=YEAR,
                      layer=layer, variable=variable, category=clean(lab_mk[c]), value=acc[c],
                      share=acc[c] / r_total, source_id=SOURCE_ID)
                 for c in kept if acc[c]]
    return rows


def transform() -> tuple[pd.DataFrame, dict]:
    labels: dict = {}
    rows = []
    muni_to_nuts3 = municipality_nuts3()
    for tid in TABLES:
        rows += read_table(tid, labels, muni_to_nuts3)
    covered = {(r["layer"], r["variable"], r["region_id"]) for r in rows}
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    gaps = []
    for layer, variable, _ in TABLES.values():
        for level in GAP_LEVELS:
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if (layer, variable, rid) not in covered:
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
