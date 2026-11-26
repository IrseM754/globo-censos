"""Portugal, INE annual estimates of resident population by nationality and by birthplace -> common format.

Reads   data/raw/portugal/ine_estimativas/<varcd>.{meta,PT,EN}.json   (download_ine_portugal.py)
Writes  data/processed/portugal_ine_estimativas.csv and the .labels_en.json sidecar

Newest official figures for Portugal (QUESTIONS.md Q58): the annual estimates of resident population at 31 December
(2025: published 22 June 2026, based on administrative sources), whole resident population, for Portugal as a whole
only (INE does not publish these estimates per region; the regions keep the 2021 census of the Eurostat hub):
  0006029  citizenship_country     every nationality; never merged with the Eurostat hub (build_dev_geojson.py gives
                                   it the "__national" key)
  0006031  country_of_birth_group  Portugal / Foreign / Unknown only: a variant of the country-of-birth mode, the
                                   2021 census by country stays the main variable (QUESTIONS.md Q66)

Categories as published in the Portuguese edition (rule 3), English names from INE's English edition (sidecar).
The second dimension of each indicator is a tree: Total = Portugal + Foreign + Unknown (level 2), Foreign = every
country (level 3, nationality only); the leaves are kept and the identities are checked exactly. Categories with 0
residents are dropped. Every other NUTS 0 region of the NUTS 2024 catalogue gets 'no data'.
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
INDICATORS = {"0006029": "citizenship_country", "0006031": "country_of_birth_group"}
LAYER = "culture"
TOTAL, FOREIGN = "T", "EST"


def levels(varcd: str) -> dict[str, str]:
    """Category code -> level in the indicator's tree (1 total, 2 Portugal/Foreign/Unknown, 3 countries)."""
    meta = json.loads((RAW / f"{varcd}.meta.json").read_text(encoding="utf-8"))[0]
    out = {}
    for group in meta["Dimensoes"]["Categoria_Dim"]:
        for key, cats in group.items():
            if key.startswith("Dim_Num5_"):
                for c in cats:
                    out[c["cat_id"]] = c["categ_nivel"]
    return out


def cells(varcd: str, lang: str) -> tuple[int, dict[str, tuple[str, float]]]:
    """(year, {code: (label, value)}) of one language edition."""
    j = json.loads((RAW / f"{varcd}.{lang}.json").read_text(encoding="utf-8"))[0]
    (year,) = j["Dados"].keys()
    out = {}
    for r in j["Dados"][year]:
        if (r["geocod"], r["dim_3"], r["dim_4"]) != ("PT", "T", "T"):
            raise ValueError(f"unexpected cell {r}")
        out[r["dim_5"]] = (r["dim_5_t"].strip(), float(r["valor"]))
    return int(year), out


def indicator_rows(varcd: str, variable: str) -> tuple[list[dict], dict]:
    lvl = levels(varcd)
    year, pt = cells(varcd, "PT")
    year_en, en = cells(varcd, "EN")
    if year != year_en or {k: v[1] for k, v in pt.items()} != {k: v[1] for k, v in en.items()}:
        raise ValueError(f"{varcd}: the Portuguese and English editions differ")
    val = {k: v for k, (_, v) in pt.items()}
    top = [k for k in val if lvl.get(k) == "2"]
    countries = [k for k in val if lvl.get(k) == "3"]
    if abs(sum(val[k] for k in top) - val[TOTAL]) > 0.5:
        raise ValueError(f"{varcd}: Portugal + Foreign + Unknown != Total")
    if countries and abs(sum(val[k] for k in countries) - val[FOREIGN]) > 0.5:
        raise ValueError(f"{varcd}: countries != Foreign")
    leaves = ([k for k in top if k != FOREIGN] + countries) if countries else top
    total = val[TOTAL]
    rows, labels = [], {}
    for code in leaves:
        if val[code] <= 0:
            continue
        name = pt[code][0]
        labels[name] = en[code][0]
        rows.append(dict(region_id="PT", level="NUTS0", boundary_version="NUTS2024", year=year, layer=LAYER,
                         variable=variable, category=name, value=val[code], share=val[code] / total,
                         source_id=SOURCE_ID))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    others = nuts[(nuts["boundary_version"] == "NUTS2024") & (nuts["level"] == "NUTS0") & (nuts["region_id"] != "PT")]
    rows += [dict(region_id=rid, level="NUTS0", boundary_version="NUTS2024", year=year, layer=LAYER, variable=variable,
                  category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for rid in others["region_id"]]
    return rows, labels


def transform() -> tuple[pd.DataFrame, dict]:
    rows, labels = [], {}
    for varcd, variable in INDICATORS.items():
        r, lab = indicator_rows(varcd, variable)
        rows += r
        labels[variable] = lab
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; categories in Portugal",
          d.groupby("variable")["category"].nunique().to_dict())
    print(d[d["variable"] == "country_of_birth_group"][["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
