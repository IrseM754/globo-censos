"""Ireland, older census figures (CSO SAPS via PxStat; download_cso_ireland_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/eire/cso_saps2022_timeline/<table>.json
Writes  data/processed/eire_cso_saps2022_timeline.parquet

Same variables, layers and levels as transform_cso_ireland.py; categories as published by the CSO in each table
(English). Each table is one answer per person: the categories must add up exactly to the published total of every
area (checked); share = value / total; zeros not written.
  2016  (census 24 April 2016) ethnicity, religion, country of birth, citizenship by local electoral area, from the
        tables the CSO retabulated on the 2019 LEAs (= the LEAs of the 2022 SAPS) -> LAU 2024, matched by LEA name
        (case and dashes ignored, as in the base transform; the two Athlones by their county). The CSO publishes no
        figures for 30 of the 166 LEAs (all of County Cork, parts of Dublin, Kildare, Meath and Wexford): 'no data'.
        Ethnicity and religion for NUTS 3 and the State from the 2016 tables by county (below).
  2011 and 2016, ethnicity and religion by administrative county / city -> NUTS 3 and the State as sums of the
        counties. Today's NUTS 3 regions are groups of whole counties: each county (the four Dublin authorities, the
        city and county councils and both Tipperaries taken as their county) is assigned to the one NUTS 3 region
        that the LEAs of that county belong to (checked: one region per county, every region covered). The 2011
        LEAs were different units, so there are no municipal figures for 2011.
Country of birth and citizenship only by LEA, as in the base transform (Eurostat fills NUTS 3 and the State).
NUTS 2 is not published (as in the base transform): 'no data'.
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

SOURCE_ID = "eire/cso_saps2022_timeline"
RAW = schema.RAW_DIR / "eire" / "cso_saps2022_timeline"
OUT = schema.PROCESSED_DIR / "eire_cso_saps2022_timeline.parquet"
TOTAL = "T"
DUBLIN = {"dublin city", "south dublin", "fingal", "dún laoghaire rathdown"}
# year -> [(table, statistic code or None, layer, variable, levels)]
TABLES = {
    2016: [("SAP2016T2T2LEA19", None, "culture", "ethnicity", ("LAU",)),
           ("SAP2016T2T4LEA19", None, "religion", "religion", ("LAU",)),
           ("SAP2016T2T1LEA19", "SAP2016T2T1C01", "culture", "country_of_birth", ("LAU",)),
           ("SAP2016T2T1LEA19", "SAP2016T2T1C02", "culture", "citizenship_country", ("LAU",)),
           ("SAP2016T2T2CTY", None, "culture", "ethnicity", ("NUTS3", "NUTS0")),
           ("SAP2016T2T4CTY", None, "religion", "religion", ("NUTS3", "NUTS0"))],
    2011: [("SAP2011T2T2CTY", None, "culture", "ethnicity", ("NUTS3", "NUTS0")),
           ("SAP2011T2T4CTY", None, "religion", "religion", ("NUTS3", "NUTS0"))],
}


def county_key(name: str) -> str:
    n = base.norm(name)
    n = re.sub(r"\s+(city and county|county|city)$", "", n)
    if n in DUBLIN:
        return "dublin"
    if "tipperary" in n:
        return "tipperary"
    return n


def ordered(cat: dict) -> list[str]:
    idx = cat["index"]
    return idx if isinstance(idx, list) else sorted(idx, key=idx.get)


def read(table: str, statistic: str | None) -> tuple[int, dict[str, str], dict[str, dict[str, float]]]:
    """(year, {area code: label}, {area code: {category label: value, TOTAL: total}})."""
    d = json.loads((RAW / f"{table}.json").read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    if ids[0] != "STATISTIC" or len(ids) != 4 or size[1] != 1:
        raise ValueError(f"{table}: unexpected dimensions {ids} {size}")
    (year,) = ordered(d["dimension"][ids[1]]["category"])
    stats = ordered(d["dimension"]["STATISTIC"]["category"])
    if statistic is None and len(stats) != 1:
        raise ValueError(f"{table}: several statistics {stats}")
    si = stats.index(statistic) if statistic else 0
    # the category dimension is the one with the total item (its position differs between tables)
    cat_pos = next(i for i in (2, 3) if TOTAL in ordered(d["dimension"][ids[i]]["category"]))
    area_pos = 5 - cat_pos
    areas, cats = d["dimension"][ids[area_pos]]["category"], d["dimension"][ids[cat_pos]]["category"]
    a_codes, c_codes = ordered(areas), ordered(cats)
    stride = {3: 1, 2: size[3]}
    vals = d["value"]
    out = {}
    for ai, a in enumerate(a_codes):
        row = {}
        cell = [vals[si * size[2] * size[3] + ai * stride[area_pos] + ci * stride[cat_pos]]
                for ci in range(len(c_codes))]
        if cell[c_codes.index(TOTAL)] is None:
            continue   # area not published (its cells are empty, at most a 0 in "Not stated")
        for c, v in zip(c_codes, cell):
            if v is None:
                raise ValueError(f"{table} {a} {c}: no value")
            row[TOTAL if c == TOTAL else cats["label"][c]] = float(v)
        if sum(v for k, v in row.items() if k != TOTAL) != row[TOTAL]:
            raise ValueError(f"{table} {areas['label'][a]}: categories do not add up to the total")
        out[a] = row
    return int(year), dict(areas["label"]), out


def transform() -> pd.DataFrame:
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    ie_lau = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("IE_")]
    lau_by_name: dict[str, list[str]] = {}
    for r, n in zip(ie_lau["region_id"], ie_lau["name"]):
        lau_by_name.setdefault(base.norm(n), []).append(r)
    lau_n3 = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str).set_index("lau_id")["nuts3"]
    ie_n3 = set(reg.loc[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("IE"), "region_id"])
    # LEA -> LAU, and county -> NUTS 3, from the 2016 LEA labels ("<LEA>, <county>"). A name shared by two LAU units
    # (Athlone, Roscommon / Westmeath) is resolved by the NUTS 3 region of its county, known from the other LEAs.
    _, lea_labels, _ = read("SAP2016T2T4LEA19", None)
    county_n3: dict[str, set[str]] = {}
    lea_lau, shared = {}, []
    for code, label in lea_labels.items():
        lea, county = label.rsplit(",", 1)
        ids = lau_by_name.get(base.norm(lea), [])
        if not ids:
            raise ValueError(f"LEA {label!r} not in LAU 2024")
        if len(ids) > 1:
            shared.append((code, ids, county_key(county)))
            continue
        lea_lau[code] = ids[0]
        county_n3.setdefault(county_key(county), set()).add(lau_n3[ids[0]])
    for code, ids, county in shared:
        match = [r for r in ids if {lau_n3[r]} == county_n3.get(county)]
        if len(match) != 1:
            raise ValueError(f"LEA {lea_labels[code]!r}: cannot tell {ids} apart")
        lea_lau[code] = match[0]
    if len(set(lea_lau.values())) != len(ie_lau):
        raise ValueError("LEAs do not cover the Irish LAU units one to one")
    if any(len(s) != 1 for s in county_n3.values()) or set().union(*county_n3.values()) != ie_n3:
        raise ValueError(f"counties are not whole NUTS 3 regions: {county_n3}")
    county_n3 = {k: next(iter(s)) for k, s in county_n3.items()}

    rows = []
    for year, tables in TABLES.items():
        for table, stat, layer, variable, levels in tables:
            y, labels, data = read(table, stat)
            if y != year:
                raise ValueError(f"{table}: year {y}")
            frame = pd.DataFrame(data).T.drop(columns=TOTAL)
            if table.endswith("LEA19"):
                units = frame.set_axis([lea_lau[c] for c in frame.index])
                n3 = frame.iloc[0:0]
            else:
                keys = [county_key(labels[c]) for c in frame.index]
                if set(keys) != set(county_n3):
                    raise ValueError(f"{table}: counties {sorted(set(keys) ^ set(county_n3))}")
                units = frame.iloc[0:0]
                n3 = frame.groupby([county_n3[k] for k in keys]).sum()
            series = {"LAU": ("LAU2024", units), "NUTS3": ("NUTS2024", n3),
                      "NUTS0": ("NUTS2024", pd.DataFrame({"IE": n3.sum()}).T)}
            for level in levels:
                bv, df = series[level]
                for rid, s in df.iterrows():
                    s = s[s > 0]
                    tot = s.sum()
                    rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=layer,
                                  variable=variable, category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                             for c, v in s.items()]
            print(year, variable, table, {lv: len(series[lv][1]) for lv in levels})
    # 'no data' for every other region of the levels the base transform covers (NUTS 2 is never published)
    have = {(r["year"], r["variable"], r["region_id"]) for r in rows}
    combos = {(r["year"], r["layer"], r["variable"]) for r in rows}
    gaps = [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for year, layer, variable in combos
            for bv, lvl, rid in zip(reg["boundary_version"], reg["level"], reg["region_id"])
            if (bv, lvl) in base.GAP_LEVELS and (year, variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
