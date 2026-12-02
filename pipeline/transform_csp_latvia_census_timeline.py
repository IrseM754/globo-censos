"""Latvia, Population and Housing Censuses 2000 and 2011 (CSP, download_csp_latvia_census_timeline.py) -> common
format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/latvija/csp_census_timeline/*.json
Writes  data/processed/latvija_csp_census_timeline.parquet (parquet: the LAU "no data" rows of all Europe make a CSV ~90 MB) and the .labels_en.json sidecar

Tables:
  TSG11-060  ethnicity (17 items)                          -> culture/ethnicity         2011
  TSG11-051  citizenship (status and country)              -> culture/citizenship       2011
  TSG11-061  country of birth (ethnicity = total)          -> culture/country_of_birth  2011
  TSK00-104  ethnicity (12 items)                          -> culture/ethnicity         2000
No other source of the project covers Latvia in 2000 or 2011 for these variables (the register timeline starts in
2016; csp_census2011 has only the language spoken at home).

`category` = Latvian label as published (leading hierarchy dots removed); English label of the same code in the
sidecar. The first item is the total; subtotals of other items are left out of the partition: citizenship
"citizens of foreign countries" (= the countries listed under it + "citizens of other countries") and country of
birth "foreign countries" (= the countries listed under it). Every partition must add up exactly to the published
total; share = value / total. Cells published as "." (confidential, CSP symbol) are never filled: the residual
"Not published (confidential)" = published total - published items closes the partition (QUESTIONS.md Q16 = B; in
2011 only the Livs of Jūrmala, 4 persons, among the units used).

Geography: only units identical to the project's boundaries: the whole country (NUTS0 LV and NUTS2 LV00, same
territory) and the seven cities under state jurisdiction that are still municipalities of their own with the same
territory (Rīga, Daugavpils, Jelgava, Jūrmala, Liepāja, Rēzekne, Ventspils -> LAU 2024 `LV_000N000`, names checked).
The 2011 statistical regions (LV006 Rīga = the city alone, LV007 Pierīga...) differ from the NUTS 2024 regions
(LV00A Rīga = city + surroundings), the 2011 municipalities and the 2000 districts predate the 2021 and 2009 reforms,
and Jēkabpils and Valmiera cities were merged into new municipalities in 2021: all of them get 'no data'. Every other
NUTS 2024 NUTS0/2/3 and LAU 2024 region gets 'no data' for each (variable, year).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "latvija/csp_census_timeline"
RAW = schema.RAW_DIR / "latvija" / "csp_census_timeline"
OUT = schema.PROCESSED_DIR / "latvija_csp_census_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "latvija_csp_census_timeline.labels_en.json"
COUNTRY_REGIONS = [("LV", "NUTS0", "NUTS2024"), ("LV00", "NUTS2", "NUTS2024")]
# English city label (as published, both tables) -> LAU 2024 id
CITIES = {"Riga": "LV_0001000", "Daugavpils": "LV_0002000", "Jelgava": "LV_0003000", "Jūrmala": "LV_0004000",
          "Jurmala": "LV_0004000", "Liepāja": "LV_0005000", "Liepaja": "LV_0005000", "Rēzekne": "LV_0006000",
          "Rezekne": "LV_0006000", "Ventspils": "LV_0007000"}
LAU_NAMES = {"LV_0001000": "Rīga", "LV_0002000": "Daugavpils", "LV_0003000": "Jelgava", "LV_0004000": "Jūrmala",
             "LV_0005000": "Liepāja", "LV_0006000": "Rēzekne", "LV_0007000": "Ventspils"}
# table -> (year, layer, variable, category dimension, area dimension, English labels excluded from the partition)
TABLES = {
    "TSG11-060": (2011, "culture", "ethnicity", "Tautība",
                  "Statistiskā reģiona un administratīvās teritorijas nosaukums", set()),
    "TSG11-051": (2011, "culture", "citizenship", "Valstiskā piederība", "Teritoriālā vienība",
                  {"citizens of foreign countries"}),
    "TSG11-061": (2011, "culture", "country_of_birth", "Dzimšanas valsts",
                  "Statistiskā reģiona un administratīvās teritorijas nosaukums", {"foreign countries"}),
    "TSK00-104": (2000, "culture", "ethnicity", "Tautība", "Pilsēta, rajons", set()),
}
RESIDUAL = schema.NOT_PUBLISHED_CONFIDENTIAL
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}


def clean(s) -> str:
    return " ".join(str(s).replace("…", "...").split()).lstrip(".").strip()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def have_raw() -> bool:
    return all((RAW / f"{t}.{lang}.json").is_file() for t in TABLES for lang in ("en", "lv"))


def ordered(js: dict, dim: str) -> list[str]:
    idx = js["dimension"][dim]["category"]["index"]
    return sorted(idx, key=idx.get)


def cells(js: dict, area: str, cat: str) -> dict:
    """{(area code, category code): value}; every other dimension has 1 item."""
    ids, sizes = js["id"], js["size"]
    for d, n in zip(ids, sizes):
        if d not in (area, cat) and n != 1:
            raise ValueError(f"dimension {d} is not fixed to one item")
    strides, s = {}, 1
    for d, n in zip(reversed(ids), reversed(sizes)):
        strides[d] = s
        s *= n
    a, c = js["dimension"][area]["category"]["index"], js["dimension"][cat]["category"]["index"]
    return {(ak, ck): js["value"][ap * strides[area] + cp * strides[cat]] for ak, ap in a.items() for ck, cp in c.items()}


def targets(js_en: dict, area: str) -> dict[str, list[tuple[str, str, str]]]:
    """{area code: [(region_id, level, boundary_version)]}: the country and the seven state cities."""
    out = {}
    for code, label in js_en["dimension"][area]["category"]["label"].items():
        name = clean(label)
        if name.upper() == "LATVIA":
            out[code] = COUNTRY_REGIONS
            continue
        first = name.split()[0]
        if first in CITIES and "city" in name.lower():
            out[code] = [(CITIES[first], "LAU", "LAU2024")]
    found = sorted(r for t in out.values() for r, lv, _ in t if lv == "LAU")
    if found != sorted(LAU_NAMES):
        raise ValueError(f"state cities found: {found}")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    lau = dict(zip(reg["region_id"], reg["name"]))
    for rid, name in LAU_NAMES.items():
        if lau.get(rid) != name:
            raise ValueError(f"{rid}: LAU name {lau.get(rid)!r} != {name!r}")
    labels: dict = {}
    rows, totals = [], {}
    for tid, (year, layer, variable, cat, area, excluded) in TABLES.items():
        en, lv = load(RAW / f"{tid}.en.json"), load(RAW / f"{tid}.lv.json")
        if en["value"] != lv["value"] or ordered(en, cat) != ordered(lv, cat):
            raise ValueError(f"{tid}: en and lv extracts differ")
        lab_en = en["dimension"][cat]["category"]["label"]
        lab_lv = lv["dimension"][cat]["category"]["label"]
        items = ordered(en, cat)
        total_code = items[0]
        drop = {c for c in items if clean(lab_en[c]) in excluded}
        if len(drop) != len(excluded):
            raise ValueError(f"{tid}: excluded items not found: {excluded}")
        kept = [c for c in items[1:] if c not in drop]
        data = cells(lv, area, cat)
        for code, tgts in targets(en, area).items():
            total = data[(code, total_code)]
            vals = {c: data[(code, c)] for c in kept}
            published = sum(v for v in vals.values() if v is not None)
            residual = (total or 0) - published
            suppressed = any(v is None for v in vals.values())
            if total is None or residual < 0 or (residual and not suppressed):
                raise ValueError(f"{tid} {code}: items {vals} do not add up to the total {total}")
            if residual:
                vals[RESIDUAL] = residual
            if tgts is COUNTRY_REGIONS:
                totals[(year, tid)] = total
            for c, v in vals.items():
                if not v:
                    continue
                category = RESIDUAL if c == RESIDUAL else clean(lab_lv[c])
                labels.setdefault(variable, {})[category] = RESIDUAL if c == RESIDUAL else clean(lab_en[c])
                for rid, lvl, bv in tgts:
                    rows.append(dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer,
                                     variable=variable, category=category, value=v, share=v / total,
                                     source_id=SOURCE_ID))
    for year in {y for y, _ in totals}:
        t = {k: v for k, v in totals.items() if k[0] == year}
        if len(set(t.values())) != 1:
            raise ValueError(f"{year}: country totals differ between tables: {t}")
    covered = {(r["layer"], r["variable"], r["year"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable, year in sorted({(t[1], t[2], t[0]) for t in TABLES.values()}):
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (layer, variable, year, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows")
    print(d.groupby(["year", "variable", "level"])["region_id"].nunique().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
