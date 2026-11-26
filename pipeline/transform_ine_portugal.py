"""Portugal, INE annual estimates of resident population by nationality -> common format.

Reads   data/raw/portugal/ine_estimativas/0006029.{meta,PT,EN}.json   (download_ine_portugal.py)
Writes  data/processed/portugal_ine_estimativas.csv and the .labels_en.json sidecar

Newest official figures for Portugal's nationality (QUESTIONS.md Q58): the annual estimates of resident population
at 31 December (2025: published 22 June 2026, based on administrative sources), whole resident population, for
Portugal as a whole only (INE does not publish the estimates by nationality per region; the regions keep the 2021
census of the Eurostat hub). Variable citizenship_country, never merged with the Eurostat hub (build_dev_geojson.py
gives it the "__national" key).

Categories as published in the Portuguese edition (rule 3), English names from INE's English edition (sidecar).
The indicator's nationality dimension is a tree: Total = Portugal + Foreign + Unknown, Foreign = every country
(level 3); the leaves (Portugal, each foreign country, Unknown) are kept and both identities are checked exactly.
Countries with 0 residents are dropped. Every other NUTS 0 region of the NUTS 2024 catalogue gets 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_estimativas"
RAW = schema.RAW_DIR / "portugal" / "ine_estimativas"
OUT = schema.PROCESSED_DIR / "portugal_ine_estimativas.csv"
LABELS_OUT = schema.PROCESSED_DIR / "portugal_ine_estimativas.labels_en.json"
VARCD = "0006029"
LAYER = "culture"
VARIABLE = "citizenship_country"
TOTAL, FOREIGN = "T", "EST"


def levels() -> dict[str, str]:
    """Nationality code -> level in the indicator's tree (1 total, 2 Portugal/Foreign/Unknown, 3 countries)."""
    meta = json.loads((RAW / f"{VARCD}.meta.json").read_text(encoding="utf-8"))[0]
    out = {}
    for group in meta["Dimensoes"]["Categoria_Dim"]:
        for key, cats in group.items():
            if key.startswith("Dim_Num5_"):
                for c in cats:
                    out[c["cat_id"]] = c["categ_nivel"]
    return out


def cells(lang: str) -> tuple[int, dict[str, tuple[str, float]]]:
    """(year, {code: (label, value)}) of one language edition."""
    j = json.loads((RAW / f"{VARCD}.{lang}.json").read_text(encoding="utf-8"))[0]
    (year,) = j["Dados"].keys()
    out = {}
    for r in j["Dados"][year]:
        if (r["geocod"], r["dim_3"], r["dim_4"]) != ("PT", "T", "T"):
            raise ValueError(f"unexpected cell {r}")
        out[r["dim_5"]] = (r["dim_5_t"].strip(), float(r["valor"]))
    return int(year), out


def transform() -> tuple[pd.DataFrame, dict]:
    lvl = levels()
    year, pt = cells("PT")
    year_en, en = cells("EN")
    if year != year_en or {k: v[1] for k, v in pt.items()} != {k: v[1] for k, v in en.items()}:
        raise ValueError("the Portuguese and English editions differ")
    val = {k: v for k, (_, v) in pt.items()}
    top = [k for k in val if lvl.get(k) == "2"]
    countries = [k for k in val if lvl.get(k) == "3"]
    if abs(sum(val[k] for k in top) - val[TOTAL]) > 0.5:
        raise ValueError("Portugal + Foreign + Unknown != Total")
    if abs(sum(val[k] for k in countries) - val[FOREIGN]) > 0.5:
        raise ValueError("countries != Foreign")
    leaves = [k for k in top if k != FOREIGN] + countries
    total = val[TOTAL]
    rows, labels = [], {}
    for code in leaves:
        if val[code] <= 0:
            continue
        name = pt[code][0]
        labels[name] = en[code][0]
        rows.append(dict(region_id="PT", level="NUTS0", boundary_version="NUTS2024", year=year, layer=LAYER,
                         variable=VARIABLE, category=name, value=val[code], share=val[code] / total,
                         source_id=SOURCE_ID))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    others = nuts[(nuts["boundary_version"] == "NUTS2024") & (nuts["level"] == "NUTS0") & (nuts["region_id"] != "PT")]
    rows += [dict(region_id=rid, level="NUTS0", boundary_version="NUTS2024", year=year, layer=LAYER, variable=VARIABLE,
                  category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for rid in others["region_id"]]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), ";", len(d), "categories in Portugal")
    return 0


if __name__ == "__main__":
    sys.exit(main())
