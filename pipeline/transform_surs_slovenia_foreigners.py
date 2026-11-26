"""Slovenia, SURS foreigners by group of citizenship per region (SiStat 05E1018S and 05E1014S, 1 January of the
latest year, Central Population Register) -> common format.

Reads   data/raw/eslovenia/surs_foreigners/{05E1018S,05E1014S}.{en,sl}.json   (download_surs_foreigners.py)
Writes  data/processed/slovenija_surs_foreigners.csv and the .labels_en.json sidecar

Newest official citizenship figures by region for Slovenia (QUESTIONS.md Q53, answered by the Q58 rule given for
Czechia in Q55): FOREIGN RESIDENTS ONLY, variable `foreign_citizenship_country`, base = the foreign residents,
labelled as such in the web. Slovenian citizens are not in these tables and are never derived from another source
(Q58.3: no "population minus foreigners").

Levels: Slovenia (NUTS 0, the published total of 05E1018S), the 2 cohesion regions (NUTS 2, table 05E1014S as
published, not summed) and the 12 statistical regions (NUTS 3). Regions are matched to the NUTS 2024 catalogue by
their Slovenian name; SURS writes "Posavka" for the Posavska region (SI036), the only alias. Categories: the 3 groups
of citizenship as published, Slovenian label (rule 3) and SURS's own English label of the same code -> sidecar. The
total ("Tujci - SKUPAJ") is not a category: the groups must add up exactly to it in every region (checked), and the
regions to Slovenia (checked for both tables). Every other region of the catalogue at those levels: explicit
`no data`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eslovenia/surs_foreigners"
RAW = schema.RAW_DIR / "eslovenia" / "surs_foreigners"
OUT = schema.PROCESSED_DIR / "slovenija_surs_foreigners.csv"
LABELS_OUT = schema.PROCESSED_DIR / "slovenija_surs_foreigners.labels_en.json"
LAYER, VARIABLE = "culture", "foreign_citizenship_country"
VERSION = "NUTS2024"
TABLES = {"05E1018S": ("STATISTIČNA REGIJA", "NUTS3"), "05E1014S": ("KOHEZIJSKA REGIJA", "NUTS2")}
GROUP_DIM, YEAR_DIM = "SKUPINA DRŽAVLJANSTEV", "LETO"
TOTAL_GROUP, COUNTRY = "0", "0"
ALIASES = {"Posavka": "Posavska"}


def read(table: str, lang: str) -> dict:
    return json.loads((RAW / f"{table}.{lang}.json").read_bytes().decode("utf-8-sig"))


def cube(table: str) -> tuple[int, dict, dict, dict]:
    """(year, {region code: Slovenian name}, {group code: (sl, en)}, {(region, group): value})."""
    region_dim = TABLES[table][0]
    sl, en = read(table, "sl"), read(table, "en")
    ids, size = sl["id"], sl["size"]
    for k, n in zip(ids, size):
        if k not in (region_dim, GROUP_DIM) and n != 1:
            raise ValueError(f"{table}: dimension {k} has {n} values")
    (year,) = sl["dimension"][YEAR_DIM]["category"]["index"]
    cat = {k: sl["dimension"][k]["category"] for k in ids}
    groups_en = en["dimension"][GROUP_DIM]["category"]["label"]
    if list(groups_en) != list(cat[GROUP_DIM]["label"]):
        raise ValueError(f"{table}: English and Slovenian group codes differ")
    groups = {c: (cat[GROUP_DIM]["label"][c], groups_en[c]) for c in cat[GROUP_DIM]["label"]}
    strides = {k: 1 for k in ids}
    for i in range(len(ids) - 2, -1, -1):
        strides[ids[i]] = strides[ids[i + 1]] * size[i + 1]
    values = {}
    for r, ri in cat[region_dim]["index"].items():
        for g, gi in cat[GROUP_DIM]["index"].items():
            v = sl["value"][ri * strides[region_dim] + gi * strides[GROUP_DIM]]
            if v is None:
                raise ValueError(f"{table}: missing value {r} {g}")
            values[(r, g)] = int(v)
    return int(year), cat[region_dim]["label"], groups, values


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / (VERSION + ".regions.csv"), dtype=str, keep_default_na=False)
    years, groups_seen, series = set(), {}, {"NUTS0": {}, "NUTS2": {}, "NUTS3": {}}
    country_totals = {}
    for table, (_, level) in TABLES.items():
        year, regions, groups, values = cube(table)
        years.add(year)
        for code, names in groups.items():
            if groups_seen.setdefault(code, names) != names:
                raise ValueError(f"group {code} labelled differently in {table}")
        leaves = [g for g in groups if g != TOTAL_GROUP]
        for r in regions:
            if sum(values[(r, g)] for g in leaves) != values[(r, TOTAL_GROUP)]:
                raise ValueError(f"{table} region {r}: groups do not add up to the total")
        for g in groups:
            if sum(values[(r, g)] for r in regions if r != COUNTRY) != values[(COUNTRY, g)]:
                raise ValueError(f"{table} group {g}: regions do not add up to Slovenia")
        country_totals[table] = {g: values[(COUNTRY, g)] for g in groups}
        cat = nuts[(nuts["level"] == level) & nuts["region_id"].str.startswith("SI")]
        by_name = dict(zip(cat["name"], cat["region_id"]))
        mapped = {}
        for r, name in regions.items():
            if r == COUNTRY:
                continue
            name = ALIASES.get(name, name)
            if name not in by_name:
                raise ValueError(f"{table}: region {name!r} not in the {level} catalogue")
            mapped[by_name[name]] = {g: values[(r, g)] for g in leaves}
        if set(mapped) != set(by_name.values()):
            raise ValueError(f"{table}: {level} regions differ: {sorted(set(by_name.values()) - set(mapped))}")
        series[level] = mapped
        if level == "NUTS3":
            series["NUTS0"] = {"SI": {g: values[(COUNTRY, g)] for g in leaves}}
    if len(years) != 1:
        raise ValueError(f"tables give different years: {years}")
    if len({tuple(sorted(t.items())) for t in country_totals.values()}) != 1:
        raise ValueError("the two tables give different totals for Slovenia")
    (year,) = years

    rows = []
    for level, regions in series.items():
        for rid, s in regions.items():
            total = sum(s.values())
            rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                          variable=VARIABLE, category=groups_seen[g][0], value=float(v), share=v / total,
                          source_id=SOURCE_ID) for g, v in s.items() if v > 0]
        ids = nuts.loc[nuts["level"] == level, "region_id"]   # every other region of the catalogue: explicit no data
        rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                      variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for rid in ids if rid not in regions]
    labels = {VARIABLE: {sl: en for code, (sl, en) in groups_seen.items() if code != TOTAL_GROUP}}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False, encoding="utf-8")
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.groupby("level")["region_id"].nunique().to_dict())
    print(d[d["region_id"].isin(["SI", "SI04", "SI041"])][["region_id", "category", "value", "share"]]
          .to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
