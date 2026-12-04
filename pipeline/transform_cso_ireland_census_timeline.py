"""Ireland, Census of Population 1991, 1996, 2002, 2006, 2011 and 2016 by county (CSO PxStat;
download_cso_ireland_census_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84; 1996 and 1991 = the
last censuses before 2001, shown at the timeline's first year, 2000: Q125).

Reads   data/raw/eire/cso_census_timeline/<table>.json
        (and, for the county -> NUTS 3 key, data/raw/eire/cso_saps2022_timeline/SAP2016T2T4LEA19.json, as
        transform_cso_ireland_timeline.py)
Writes  data/processed/eire_cso_census_timeline.parquet

Tables (both sexes; categories as published by the CSO, in English):
  1996  A0427 birthplace              -> culture/country_of_birth   (population usually resident in the State; as
                                         E7050 it publishes Ireland only split by county, written as "Ireland")
        The 1996 census asked neither nationality nor religion.
  1991  B1203 religion                -> religion/religion          (the 1991 column of "Population for relevant
                                         censuses", 1891 to 2002, a table of the 2002 census volume without a sex
                                         dimension, by the 26 counties: Dublin and Tipperary each as one county)
  2002  B0436 nationality             -> culture/citizenship_country
        B0442 birthplace              -> culture/country_of_birth
        B1206 religion                -> religion/religion
        B1105 ability to speak Irish  -> language/irish_speaking_ability   (population aged 3+)
  2006  C0501 ethnic or cultural background -> culture/ethnicity
        C1307 religion                -> religion/religion
        C0905 ability to speak Irish  -> language/irish_speaking_ability   (population aged 3+)
        C1317 nationality             -> culture/citizenship_country   (State only: religion by nationality, the
        C1315 birthplace              -> culture/country_of_birth       "All religions" figures; no county table)
  2011 and 2016 (census 10 April 2011, 24 April 2016; population usually resident and present in the State, as
  B0436/B0442; one table holds both years):
        E7002 nationality             -> culture/citizenship_country
        E7050 birthplace              -> culture/country_of_birth       (Aggregate Town or Rural Area = "State")
  Ethnicity and religion for 2011 and 2016 by county are already in eire/cso_saps2022_timeline
  (transform_cso_ireland_timeline.py), so they are not repeated here.
Each table lists a total, some published subtotals and the items inside them. The subtotals named in GROUPS are left
out and their published items kept, except in B0442, where the published "Ireland" row is kept instead of its split
into "county of usual residence" / "other county" (a split by county, not by country of birth). The remaining items
must add up exactly to the published total of every area (checked); share = value / total; zeros not written.
E7050 publishes no "Ireland" row, only its split into "county of usual residence" / "other county"; their exact sum
is written as "Ireland", the category of B0442 (the same country, split by county of residence, not by country).
E7002 changed its dual-nationality breakdown in 2016 (CSO note): in 2011 "Irish-Other" holds the dual Irish not in
"Irish-American", "Irish-UK" or "Irish-Other European"; in 2016 it is a narrower residual. Labels kept as published.

Geography: the tables are by county (the 2002/2006 administrative counties and cities, or the 26 counties; E7002 and
E7050 give 2011 too on the 2014 local authorities: Limerick and Waterford "City and County", one Tipperary). Each
county is taken whole (the four Dublin authorities, the cities and counties of Cork, Galway, Limerick and Waterford,
and North and South Tipperary as their county; where the table has both the county row and its parts, the parts are
checked to add up to the county row) and assigned to the one NUTS 3 region of today that the 2019 local electoral
areas of that county belong to, as in transform_cso_ireland_timeline.py (checked: one region per county, every region
covered). NUTS 3 = sum of its whole counties; NUTS 0 = the published State row (checked against the counties).
NUTS 2 is not published (as in the base source) and there are no figures on today's local electoral areas (LAU):
'no data'. Nationality and birthplace are written for NUTS 3 and the State in 2002, 2011 and 2016, and for the State
only in 2006 (the CSO publishes no 2006 county table of them: NUTS 3 stays 'no data' that year).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_cso_ireland as base  # noqa: E402
import transform_cso_ireland_timeline as tl  # noqa: E402

SOURCE_ID = "eire/cso_census_timeline"
RAW = schema.RAW_DIR / "eire" / "cso_census_timeline"
OUT = schema.PROCESSED_DIR / "eire_cso_census_timeline.parquet"
BOTH = "Both sexes"
PROVINCES = {"state", "leinster", "munster", "connacht", "ulster (part of)"}
IRELAND_SPLIT = ("Ireland - county of usual residence", "Ireland - county other than county of usual residence")
# dimensions other than sex, area and item: the category taken
FIXED = {"Aggregate Town or Rural Area": "State"}
# (table, year) -> (layer, variable, total item, published subtotals left out, {new item: published items summed})
TABLES = {
    ("A0427", 1996): ("culture", "country_of_birth", "All countries", set(), {"Ireland": IRELAND_SPLIT}),
    ("B1203", 1991): ("religion", "religion", "All religions", set(), {}),
    ("B0436", 2002): ("culture", "citizenship_country", "All nationalities", {"All Irish"}, {}),
    ("B0442", 2002): ("culture", "country_of_birth", "All countries",
              {"Ireland - county of usual residence", "Ireland - county other than county of usual residence",
               "All countries excluding Ireland", "EU 15 excluding Ireland", "Other Europe (19)", "Africa (2)",
               "Asia (2)", "America (2)"}, {}),
    ("B1206", 2002): ("religion", "religion", "All religions", set(), {}),
    # ("B1105", 2002): ("language", "irish_speaking_ability", "Population", set(), {}),  # not shown until Q102.1
    ("C0501", 2006): ("culture", "ethnicity", "All ethnic or cultural backgrounds", set(), {}),
    ("C1307", 2006): ("religion", "religion", "All religions", set(), {}),
    # ("C0905", 2006): ("language", "irish_speaking_ability", "Population", set(), {}),  # not shown until Q102.1
    ("E7002", 2011): ("culture", "citizenship_country", "All nationalities", set(), {}),
    ("E7002", 2016): ("culture", "citizenship_country", "All nationalities", set(), {}),
    ("E7050", 2011): ("culture", "country_of_birth", "All countries", set(), {"Ireland": IRELAND_SPLIT}),
    ("E7050", 2016): ("culture", "country_of_birth", "All countries", set(), {"Ireland": IRELAND_SPLIT}),
}
# State-only tables (no area dimension), crossed with religion: (table, year) -> (layer, variable, item dimension,
# total item, published subtotals left out). The "All religions" (and "Both sexes") figures are taken.
STATE_TABLES = {
    ("C1317", 2006): ("culture", "citizenship_country", "Nationality", "All nationalities",
                      {"All Irish", "Non-Irish", "EU25 excluding Irish", "Other European (3)", "African (1)",
                       "Asian (1)", "American (1)"}),
    ("C1315", 2006): ("culture", "country_of_birth", "Birthplace", "All countries", set(IRELAND_SPLIT)),
}
STATE_FIXED = {"Religion": "All religions", "Sex": BOTH}
RAW_TABLES = sorted({t for t, _ in TABLES} | {t for t, _ in STATE_TABLES})


def clean(label: str) -> str:
    return re.sub(r"\s+", " ", label).strip()


def county_key(label: str) -> str:
    if "laoghaire" in base.norm(label):
        return "dublin"
    return tl.county_key(label)


def read(table: str, year: int) -> dict[str, dict[str, float]]:
    """{area label: {item label: value}} for both sexes and the given census year."""
    d = json.loads((RAW / f"{table}.json").read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    dims = {k: d["dimension"][k] for k in ids}
    if not ids[-1].startswith("TLIST") or size[0] != 1:
        raise ValueError(f"{table}: unexpected dimensions {ids} {size}")
    pos = {k: {c: i for i, c in enumerate(tl.ordered(dims[k]["category"]))} for k in ids}
    labels = {k: dims[k]["category"]["label"] for k in ids}
    fixed = {ids[0]: 0}
    years = {labels[ids[-1]][c]: i for c, i in pos[ids[-1]].items()}
    if str(year) not in years:
        raise ValueError(f"{table}: no year {year} in {sorted(years)}")
    fixed[ids[-1]] = years[str(year)]
    for sex in [k for k in ids if dims[k]["label"] == "Sex"]:   # B1203 has no sex dimension (persons)
        (fixed[sex],) = [i for c, i in pos[sex].items() if labels[sex][c] == BOTH]
    for k in ids[1:-1]:
        if dims[k]["label"] in FIXED:
            (fixed[k],) = [i for c, i in pos[k].items() if labels[k][c] == FIXED[dims[k]["label"]]]
    free = [k for k in ids if k not in fixed]
    area = next(k for k in free if re.search(r"County|Province", dims[k]["label"]))
    (item,) = [k for k in free if k != area]
    stride, s = {}, 1
    for k, n in zip(reversed(ids), reversed(size)):
        stride[k] = s
        s *= n
    off = sum(i * stride[k] for k, i in fixed.items())
    out: dict[str, dict[str, float]] = {}
    for a, ai in pos[area].items():
        row = {}
        for c, ci in pos[item].items():
            v = d["value"][off + ai * stride[area] + ci * stride[item]]
            if v is None:
                raise ValueError(f"{table} {labels[area][a]} {labels[item][c]}: no value")
            row[clean(labels[item][c])] = float(v)
        out[clean(labels[area][a])] = row
    return out


def read_state(table: str, year: int, item_label: str) -> dict[str, float]:
    """{item label: value} of a State-only table for the given census year (STATE_FIXED categories elsewhere)."""
    d = json.loads((RAW / f"{table}.json").read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    dims = {k: d["dimension"][k] for k in ids}
    labels = {k: dims[k]["category"]["label"] for k in ids}
    order = {k: tl.ordered(dims[k]["category"]) for k in ids}
    stride, s = {}, 1
    for k, n in zip(reversed(ids), reversed(size)):
        stride[k] = s
        s *= n
    off, item = 0, None
    for k in ids:
        name = dims[k]["label"]
        if name == item_label:
            item = k
        elif name in STATE_FIXED:
            (i,) = [i for i, c in enumerate(order[k]) if labels[k][c] == STATE_FIXED[name]]
            off += i * stride[k]
        elif k.startswith("TLIST"):
            (i,) = [i for i, c in enumerate(order[k]) if labels[k][c] == str(year)]
            off += i * stride[k]
        elif len(order[k]) != 1:
            raise ValueError(f"{table}: unexpected dimension {name}")
    if item is None:
        raise ValueError(f"{table}: no dimension {item_label}")
    out = {}
    for i, c in enumerate(order[item]):
        v = d["value"][off + i * stride[item]]
        if v is None:
            raise ValueError(f"{table} {labels[item][c]}: no value")
        out[clean(labels[item][c])] = float(v)
    return out


def counties(table: str, data: dict[str, dict[str, float]]) -> tuple[pd.DataFrame, pd.Series]:
    """(county key x item frame of whole counties, State row)."""
    rows = {a: r for a, r in data.items() if base.norm(a) not in PROVINCES}
    by_key: dict[str, list[str]] = {}
    for a in rows:
        by_key.setdefault(county_key(a), []).append(a)
    frame = {}
    for k, areas in by_key.items():
        whole = [a for a in areas if base.norm(a) == k]
        parts = pd.DataFrame([rows[a] for a in areas if a not in whole])
        if whole:
            frame[k] = pd.Series(rows[whole[0]])
            if len(parts) and (parts.sum() != frame[k]).any():
                raise ValueError(f"{table}: parts of {k} do not add up to the county")
        else:
            frame[k] = parts.sum()
    state = pd.Series(next(r for a, r in data.items() if base.norm(a) == "state"))
    df = pd.DataFrame(frame).T
    if (df.sum() != state).any():
        raise ValueError(f"{table}: counties do not add up to the State")
    return df, state


def county_nuts3() -> dict[str, str]:
    """County key -> NUTS 3 2024, from the 2016 LEA labels ("<LEA>, <county>") of the Irish timeline source."""
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    ie_lau = reg[reg["region_id"].str.startswith("IE_")]
    lau_by_name: dict[str, list[str]] = {}
    for r, n in zip(ie_lau["region_id"], ie_lau["name"]):
        lau_by_name.setdefault(base.norm(n), []).append(r)
    lau_n3 = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str).set_index("lau_id")["nuts3"]
    _, lea_labels, _ = tl.read("SAP2016T2T4LEA19", None)
    out: dict[str, set[str]] = {}
    for label in lea_labels.values():
        lea, county = label.rsplit(",", 1)
        ids = lau_by_name.get(base.norm(lea), [])
        if len(ids) == 1:                    # names shared by two LAU units (Athlone) say nothing new
            out.setdefault(tl.county_key(county), set()).add(lau_n3[ids[0]])
    if any(len(s) != 1 for s in out.values()):
        raise ValueError(f"counties are not whole NUTS 3 regions: {out}")
    return {k: next(iter(s)) for k, s in out.items()}


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    reg = pd.concat([nuts, lau])
    ie_n3 = set(nuts.loc[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("IE"), "region_id"])
    c_n3 = county_nuts3()
    if set(c_n3.values()) != ie_n3:
        raise ValueError("counties do not cover the Irish NUTS 3 regions")
    rows = []
    for (table, year), (layer, variable, total, groups, merge) in TABLES.items():
        data = read(table, year)
        for row in data.values():
            for new, parts in merge.items():
                if new in row:
                    raise ValueError(f"{table}: {new} is already published")
                row[new] = sum(row.pop(p) for p in parts)
        df, state = counties(table, data)
        if set(df.index) != set(c_n3):
            raise ValueError(f"{table}: counties {sorted(set(df.index) ^ set(c_n3))}")
        missing = (groups | {total}) - set(df.columns)
        if missing:
            raise ValueError(f"{table}: items not found {missing}")
        items = [c for c in df.columns if c not in groups and c != total]
        for name, frame in (("counties", df), ("State", state.to_frame().T)):
            if (frame[items].sum(axis=1) != frame[total]).any():
                raise ValueError(f"{table}: items do not add up to the total ({name})")
        n3 = df[items].groupby([c_n3[k] for k in df.index]).sum()
        series = [("NUTS3", n3), ("NUTS0", pd.DataFrame({"IE": state[items]}).T)]
        for level, frame in series:
            for rid, s in frame.iterrows():
                s = s[s > 0]
                tot = s.sum()
                rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=layer,
                              variable=variable, category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                         for c, v in s.items()]
        print(year, variable, table, len(items), "categories,", "State total", int(state[total]))
    for (table, year), (layer, variable, item_label, total, groups) in STATE_TABLES.items():
        state = read_state(table, year, item_label)
        missing = (groups | {total}) - set(state)
        if missing:
            raise ValueError(f"{table}: items not found {missing}")
        items = {c: v for c, v in state.items() if c not in groups and c != total}
        if sum(items.values()) != state[total]:
            raise ValueError(f"{table}: items add up to {sum(items.values())}, total {state[total]}")
        rows += [dict(region_id="IE", level="NUTS0", boundary_version="NUTS2024", year=year, layer=layer,
                      variable=variable, category=c, value=v, share=v / state[total], source_id=SOURCE_ID)
                 for c, v in items.items() if v > 0]
        print(year, variable, table, len(items), "categories,", "State total", int(state[total]), "(State only)")
    have = {(r["year"], r["variable"], r["region_id"]) for r in rows}
    combos = {(r["year"], r["layer"], r["variable"]) for r in rows}
    gaps = [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for year, layer, variable in sorted(combos)
            for bv, lvl, rid in zip(reg["boundary_version"], reg["level"], reg["region_id"])
            if (bv, lvl) in base.GAP_LEVELS and (year, variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), {}


def have_raw() -> bool:
    return all((RAW / f"{t}.json").is_file() for t in RAW_TABLES)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=OUT.parent, help="output folder (default data/processed)")
    args = ap.parse_args()
    df, _ = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / OUT.name
    df.to_parquet(out, index=False)
    print(out, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
