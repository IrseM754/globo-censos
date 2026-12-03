"""Ireland, Census of Population 2002 and 2006 by county (CSO PxStat; download_cso_ireland_census_timeline.py) ->
common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/eire/cso_census_timeline/<table>.json
        (and, for the county -> NUTS 3 key, data/raw/eire/cso_saps2022_timeline/SAP2016T2T4LEA19.json, as
        transform_cso_ireland_timeline.py)
Writes  data/processed/eire_cso_census_timeline.parquet

Tables (both sexes; categories as published by the CSO, in English):
  2002  B0436 nationality             -> culture/citizenship_country
        B0442 birthplace              -> culture/country_of_birth
        B1206 religion                -> religion/religion
        B1105 ability to speak Irish  -> language/irish_speaking_ability   (population aged 3+)
  2006  C0501 ethnic or cultural background -> culture/ethnicity
        C1307 religion                -> religion/religion
        C0905 ability to speak Irish  -> language/irish_speaking_ability   (population aged 3+)
Each table lists a total, some published subtotals and the items inside them. The subtotals named in GROUPS are left
out and their published items kept, except in B0442, where the published "Ireland" row is kept instead of its split
into "county of usual residence" / "other county" (a split by county, not by country of birth). The remaining items
must add up exactly to the published total of every area (checked); share = value / total; zeros not written.

Geography: the tables are by county (the 2002/2006 administrative counties and cities, or the 26 counties). Each
county is taken whole (the four Dublin authorities, the cities and counties of Cork, Galway, Limerick and Waterford,
and North and South Tipperary as their county; where the table has both the county row and its parts, the parts are
checked to add up to the county row) and assigned to the one NUTS 3 region of today that the 2019 local electoral
areas of that county belong to, as in transform_cso_ireland_timeline.py (checked: one region per county, every region
covered). NUTS 3 = sum of its whole counties; NUTS 0 = the published State row (checked against the counties).
NUTS 2 is not published (as in the base source) and there are no figures on today's local electoral areas (LAU):
'no data'. Nationality and birthplace are written for NUTS 3 and the State (2002 only: the CSO publishes no 2006
county table of them; the 2006 State figure is Eurostat's, europa/eurostat_migr_pop1ctz_timeline).
"""
from __future__ import annotations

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
# table -> (year, layer, variable, total item, published subtotals left out)
TABLES = {
    "B0436": (2002, "culture", "citizenship_country", "All nationalities", {"All Irish"}),
    "B0442": (2002, "culture", "country_of_birth", "All countries",
              {"Ireland - county of usual residence", "Ireland - county other than county of usual residence",
               "All countries excluding Ireland", "EU 15 excluding Ireland", "Other Europe (19)", "Africa (2)",
               "Asia (2)", "America (2)"}),
    "B1206": (2002, "religion", "religion", "All religions", set()),
    # "B1105": (2002, "language", "irish_speaking_ability", "Population", set()),   # not shown until QUESTIONS.md Q102.1
    "C0501": (2006, "culture", "ethnicity", "All ethnic or cultural backgrounds", set()),
    "C1307": (2006, "religion", "religion", "All religions", set()),
    # "C0905": (2006, "language", "irish_speaking_ability", "Population", set()),   # not shown until QUESTIONS.md Q102.1
}


def clean(label: str) -> str:
    return re.sub(r"\s+", " ", label).strip()


def county_key(label: str) -> str:
    if "laoghaire" in base.norm(label):
        return "dublin"
    return tl.county_key(label)


def read(table: str) -> tuple[int, dict[str, dict[str, float]]]:
    """(year, {area label: {item label: value}}) for both sexes."""
    d = json.loads((RAW / f"{table}.json").read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    dims = {k: d["dimension"][k] for k in ids}
    (year,) = tl.ordered(dims[ids[-1]]["category"])
    if not ids[-1].startswith("TLIST") or size[0] != 1 or size[-1] != 1:
        raise ValueError(f"{table}: unexpected dimensions {ids} {size}")
    sex = next(k for k in ids if dims[k]["label"] == "Sex")
    area = next(k for k in ids if re.search(r"County|Province", dims[k]["label"]) and k != sex)
    item = next(k for k in ids[1:-1] if k not in (sex, area))
    stride, s = {}, 1
    for k, n in zip(reversed(ids), reversed(size)):
        stride[k] = s
        s *= n
    pos = {k: {c: i for i, c in enumerate(tl.ordered(dims[k]["category"]))} for k in ids}
    labels = {k: dims[k]["category"]["label"] for k in ids}
    (si,) = [i for c, i in pos[sex].items() if labels[sex][c] == BOTH]
    out: dict[str, dict[str, float]] = {}
    for a, ai in pos[area].items():
        row = {}
        for c, ci in pos[item].items():
            v = d["value"][si * stride[sex] + ai * stride[area] + ci * stride[item]]
            if v is None:
                raise ValueError(f"{table} {labels[area][a]} {labels[item][c]}: no value")
            row[clean(labels[item][c])] = float(v)
        out[clean(labels[area][a])] = row
    return int(year), out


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
    for table, (year, layer, variable, total, groups) in TABLES.items():
        y, data = read(table)
        if y != year:
            raise ValueError(f"{table}: year {y}")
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
    have = {(r["year"], r["variable"], r["region_id"]) for r in rows}
    combos = {(r["year"], r["layer"], r["variable"]) for r in rows}
    gaps = [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for year, layer, variable in sorted(combos)
            for bv, lvl, rid in zip(reg["boundary_version"], reg["level"], reg["region_id"])
            if (bv, lvl) in base.GAP_LEVELS and (year, variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), {}


def have_raw() -> bool:
    return all((RAW / f"{t}.json").is_file() for t in TABLES)


def main() -> int:
    df, _ = transform()
    df.to_parquet(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
