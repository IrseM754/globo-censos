"""Albanian Census 2023 (INSTAT PX-Web, JSON-stat) -> common format.

Tables by prefecture (CENS_12 ethnicity, CENS_13 religion, CENS_14 language usually spoken at home,
CENS_9 country of birth, CENS_5 citizenship) give the 12 prefectures = NUTS3 (NUTS2024 AL011-AL035,
matched by name ignoring diacritics); the national tables (CE14-CE16, CE11, CE5) give Albania = NUTS0 (AL).
Country of birth and citizenship share their variable names with the Eurostat census hub (which has no
Albanian data), so build_dev_geojson.py gives them the "__national" suffix (own modes). Only sex "Total" is used. The partition of
published categories (everything except "Total") must add up exactly to the published Total
(checked); share = value / Total. Cells flagged '..' would leave a partition incomplete -> 'no data'
(none occur in the sex-total cells). `category` keeps the Albanian label; the English label of the
English interface goes to the sidecar .labels_en.json. All other NUTS0/NUTS3 regions get 'no data'.

Writes data/processed/shqiperia_instat_census2023.csv and .labels_en.json.
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "albania/instat_census2023"
RAW = schema.RAW_DIR / "albania" / "instat_census2023"
OUT = schema.PROCESSED_DIR / "shqiperia_instat_census2023.csv"
LABELS_OUT = schema.PROCESSED_DIR / "shqiperia_instat_census2023.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2023
# variable -> (layer, prefecture table, national table)
TABLES = {
    "ethnicity": ("culture", "CENS_12", "CE14"),
    "religion": ("religion", "CENS_13", "CE15"),
    "language_at_home": ("language", "CENS_14", "CE16"),
    "country_of_birth": ("culture", "CENS_9", "CE11"),
    "citizenship_country": ("culture", "CENS_5", "CE5"),
}
PREFECTURE_DIM = "Qarku"
SEX_DIM, SEX_TOTAL = "Sex", "1"
TOTAL_LABEL_EN = "Total"


def fold(s: str) -> str:
    """Lower-case, no diacritics, trimmed: 'Korçë ' -> 'korce'."""
    s = unicodedata.normalize("NFKD", str(s).strip().lower())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def load(table: str, lang: str) -> dict:
    return json.loads((RAW / f"{table}.{lang}.json").read_bytes().decode("utf-8-sig"))["dataset"]


def cell(ds: dict, coords: dict) -> tuple[float | None, str | None]:
    dm = ds["dimension"]
    i = 0
    for dim, size in zip(dm["id"], dm["size"]):
        idx = dm[dim]["category"]["index"]
        i = i * size + (idx[coords[dim]] if dim in coords else 0)
    v = ds["value"][i] if isinstance(ds["value"], list) else ds["value"].get(str(i))
    return v, (ds.get("status") or {}).get(str(i))


def category_dim(ds: dict) -> str:
    return ds["dimension"]["id"][0]


def prefecture_codes() -> dict:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    al = reg[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("AL")]
    return {fold(n): rid for n, rid in zip(al["name"], al["region_id"])}


def partition(ds_en: dict, ds_sq: dict, coords: dict, where: str) -> dict | None:
    """{Albanian label: value} for one region, or None if a cell is not available."""
    cdim = category_dim(ds_en)
    cat = ds_en["dimension"][cdim]["category"]
    labels_sq = ds_sq["dimension"][category_dim(ds_sq)]["category"]["label"]
    total_code = next(c for c, lab in cat["label"].items() if lab.strip() == TOTAL_LABEL_EN)
    total, st = cell(ds_en, {**coords, cdim: total_code})
    if st:
        return None
    vals = {}
    for code in cat["index"]:
        if code == total_code:
            continue
        v, st = cell(ds_en, {**coords, cdim: code})
        if st:
            return None
        vals[" ".join(labels_sq[code].split())] = v or 0
    if sum(vals.values()) != total:
        raise ValueError(f"{where}: partition {sum(vals.values())} != total {total}")
    return {"__total__": total, **vals}


def transform() -> tuple[pd.DataFrame, dict, dict]:
    codes = prefecture_codes()
    rows, labels, skipped = [], {}, {}
    for variable, (layer, t_pref, t_nat) in TABLES.items():
        pref_en, pref_sq = load(t_pref, "en"), load(t_pref, "sq")
        nat_en, nat_sq = load(t_nat, "en"), load(t_nat, "sq")
        for ds_en, ds_sq in ((pref_en, pref_sq), (nat_en, nat_sq)):
            cen = ds_en["dimension"][category_dim(ds_en)]["category"]["label"]
            csq = ds_sq["dimension"][category_dim(ds_sq)]["category"]["label"]
            for code in cen:
                if cen[code].strip() != TOTAL_LABEL_EN:
                    labels.setdefault(variable, {})[" ".join(csq[code].split())] = " ".join(cen[code].split())
        regions = [("AL", "NUTS0", nat_en, nat_sq, {SEX_DIM: SEX_TOTAL} if SEX_DIM in nat_en["dimension"]["id"]
                    else {})]
        for qcode, qname in pref_en["dimension"][PREFECTURE_DIM]["category"]["label"].items():
            regions.append((codes[fold(qname)], "NUTS3", pref_en, pref_sq,
                            {PREFECTURE_DIM: qcode, SEX_DIM: SEX_TOTAL}))
        if len({r[0] for r in regions}) != 13:
            raise ValueError(f"{variable}: expected Albania + 12 prefectures")
        for rid, level, ds_en, ds_sq, coords in regions:
            part = partition(ds_en, ds_sq, coords, f"{variable} {rid}")
            if part is None:
                skipped.setdefault(variable, []).append(rid)
                continue
            total = part.pop("__total__")
            for cat, v in part.items():
                if v:
                    rows.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=cat, value=v,
                                     share=v / total, source_id=SOURCE_ID))
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for variable, (layer, _p, _n) in TABLES.items():
        for level in ("NUTS0", "NUTS3"):
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if (variable, rid) not in have:
                    gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                     value=None, share=None, source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels, skipped


def main() -> int:
    df, labels, skipped = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict(), "skipped:", skipped)
    return 0


if __name__ == "__main__":
    sys.exit(main())
