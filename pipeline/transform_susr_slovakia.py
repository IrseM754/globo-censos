"""Slovak census 2021 basic results (ŠÚ SR JSON of www.scitanie.sk) -> common format.

Files: see data/raw/slovensko/susr_census2021/SOURCE.md.
  Z01_11_* ethnicity        -> culture/ethnicity
  Z01_12_* another ethnicity -> culture/second_ethnicity (own map mode, QUESTIONS.md Q23.2; its published total is
                               the persons with a second ethnicity recorded, so shares are of those persons)
  Z01_14_* mother tongue    -> language/mother_tongue
  Z01_15_* religious belief -> religion/religion
Each file of a unit level (SR country, KR regions, OB municipalities) lists every published category for every
territory; the categories (one answer per person, including "iná"/other and "nezistená"/not ascertained)
must add up exactly to the published total (checked), share = value / total. Zeros are not written. A territory
whose total is 0 (no permanent residents; for the second ethnicity also no one with a second ethnicity) stays
'no data'.

`category` = Slovak label as published; the English label published in the same file (`name_en`) goes to the
.labels_en.json sidecar read by build_categories.py.

Geography:
  SK0                        -> NUTS0 SK
  kraj code (= NUTS3 code)   -> NUTS3 (name checked); SK010 also -> NUTS2 SK01 (the same region: Bratislava)
  municipality SK0xxxx<6>    -> LAU 2024 `SK_<last 6 digits>` (name checked; its NUTS3 must be the code prefix)
  NUTS2 SK02-SK04 (groups of kraje) are not published -> summed from their kraje (exact: no thresholds or
  hidden cells; approved in QUESTIONS.md Q23.1), with the note "aggregated from regions" (note.susr2021_nuts2).
Every level is checked to add up to the country. Regions without data get 'no data' (validator coverage).

Writes data/processed/slovensko_susr_census2021.parquet and the .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "slovensko/susr_census2021"
RAW = schema.RAW_DIR / "slovensko" / "susr_census2021"
OUT = schema.PROCESSED_DIR / "slovensko_susr_census2021.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "slovensko_susr_census2021.labels_en.json"
YEAR = 2021
INDICATORS = {"11": ("culture", "ethnicity", "Number of population by ethnicity"),
              "12": ("culture", "second_ethnicity", "Number of population by another ethnicity"),
              "14": ("language", "mother_tongue", "Number of population by mother tongue"),
              "15": ("religion", "religion", "Number of population by religious belief")}
UNITS = ("SR", "KR", "OB")
# NUTS2 regions published only as unions of kraje: NUTS2 code = first 4 characters of the kraj (NUTS3) code.
AGGREGATED_NUTS2 = ("SK02", "SK03", "SK04")
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}


def load(ind: str, unit: str) -> dict:
    d = json.loads((RAW / f"Z01_{ind}_SR_SK0_{unit}.json").read_text(encoding="utf-8-sig"))
    meta, table = d["meta"], d["table"]
    if meta["indicator"] != ind or meta["territoryUnit"] != unit or table["name_en"] != INDICATORS[ind][2]:
        raise ValueError(f"{ind} {unit}: unexpected file {meta} / {table['name_en']!r}")
    return table


def catalog() -> tuple[dict, dict, dict]:
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    names = {(bv, r): n for bv, r, n in zip(reg["boundary_version"], reg["region_id"], reg["name"])}
    return names, dict(zip(corr.iloc[:, 0], corr.iloc[:, 1])), reg


def norm(name) -> str:
    """Name for comparison: the census disambiguates homonyms as "Rohožník (Okres Malacky)", GISCO as
    "(okres Malacky)", "(okres (Galanta)" or "(Skalica)"; case, blanks, parentheses and the word "okres" are
    ignored (the municipality code is the actual key)."""
    return re.sub(r"[()\s]|okres", "", str(name).casefold())


def target(unit: str, code: str, name: str, names: dict, lau_to_nuts3: dict) -> list[tuple[str, str, str]]:
    if unit == "SR":
        if code != "SK0":
            raise ValueError(f"country code {code}")
        return [("SK", "NUTS0", "NUTS2024")]
    if unit == "KR":
        if names.get(("NUTS2024", code)) != name:
            raise ValueError(f"kraj {code} {name!r} != NUTS3 {names.get(('NUTS2024', code))!r}")
        return [(code, "NUTS3", "NUTS2024")] + ([("SK01", "NUTS2", "NUTS2024")] if code == "SK010" else [])
    rid = f"SK_{code[-6:]}"
    if len(code) != 12 or norm(names.get(("LAU2024", rid))) != norm(name):
        raise ValueError(f"municipality {code} {name!r} != LAU {rid} {names.get(('LAU2024', rid))!r}")
    if lau_to_nuts3[rid] != code[:5]:
        raise ValueError(f"municipality {code}: LAU {rid} is in {lau_to_nuts3[rid]}")
    return [(rid, "LAU", "LAU2024")]


def transform() -> tuple[pd.DataFrame, dict]:
    names, lau_to_nuts3, reg = catalog()
    for code in AGGREGATED_NUTS2:
        if ("NUTS2024", code) not in names:
            raise ValueError(f"NUTS2 {code} missing from the NUTS2024 catalog")
    rows, labels = [], {}
    for ind, (layer, variable, _) in INDICATORS.items():
        sums, empty = {}, []
        for unit in UNITS:
            table = load(ind, unit)
            cats = {k: v for k, v in table["names"].items() if k != "total"}
            lab = labels.setdefault(variable, {})
            for k, v in cats.items():
                if lab.get(v["name"], v["name_en"]) != v["name_en"]:
                    raise ValueError(f"{variable}: label {v['name']!r} with two English labels")
                lab[v["name"]] = v["name_en"]
            if len({v["name"] for v in cats.values()}) != len(cats):
                raise ValueError(f"{variable} {unit}: duplicated category label")
            per_cat = {}
            nuts2 = {}            # aggregated NUTS2 code -> {category: value}, summed from kraje
            for code, r in table["data"].items():
                types = r["types"]
                if set(types) - set(cats) - {"total"}:
                    raise ValueError(f"{variable} {code}: unknown categories {set(types) - set(cats)}")
                total = types["total"]["value"]
                vals = {cats[k]["name"]: v["value"] for k, v in types.items() if k != "total"}
                if any(not isinstance(v, int) or v < 0 for v in vals.values()) or sum(vals.values()) != total:
                    raise ValueError(f"{variable} {code}: partition {sum(vals.values())} != total {total}")
                if total <= 0:          # nobody counted (see docstring) -> stays 'no data'
                    target(unit, code, r["name"], names, lau_to_nuts3)
                    empty.append(code)
                    continue
                for c, v in vals.items():
                    per_cat[c] = per_cat.get(c, 0) + v
                if unit == "KR" and code[:4] in AGGREGATED_NUTS2:
                    agg = nuts2.setdefault(code[:4], {})
                    for c, v in vals.items():
                        agg[c] = agg.get(c, 0) + v
                for rid, lvl, bv in target(unit, code, r["name"], names, lau_to_nuts3):
                    rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                                  variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                             for c, v in vals.items() if v]
            if unit == "KR" and set(nuts2) != set(AGGREGATED_NUTS2):
                raise ValueError(f"{variable}: kraje found for NUTS2 {sorted(nuts2)}")
            for rid, agg in sorted(nuts2.items()):
                total = sum(agg.values())
                rows += [dict(region_id=rid, level="NUTS2", boundary_version="NUTS2024", year=YEAR, layer=layer,
                              variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                         for c, v in agg.items() if v]
            sums[unit] = per_cat
        if empty:
            print(f"{variable}: {len(empty)} territories with total 0, e.g. {empty[:3]}")
        if not sums["SR"] == sums["KR"] == sums["OB"]:
            raise ValueError(f"{variable}: regions or municipalities do not add up to the country")
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable, _ in INDICATORS.values():
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
