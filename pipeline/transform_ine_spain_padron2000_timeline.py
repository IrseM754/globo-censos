"""Spain, INE municipal register (Padrón) at 1 January 2000 (download_ine_spain_padron2000_timeline.py) -> common
format, for the first step of the timeline (QUESTIONS.md Q125: the last official figures up to 2000).

Reads   data/raw/espana/ine_padron2000_timeline/<table>_<es|en>.px.gz
Writes  data/processed/espana_ine_padron2000_timeline.csv and the .labels_en.json sidecar

"Principales series de población desde 1998" of the Padrón continuo, year 2000 (1 January 2000), both sexes:
  citizenship_country  "Españoles" (table 04004) + every foreign nationality (table 04005). Both tables are the same
                       register count: Españoles + TOTAL EXTRANJEROS = TOTAL POBLACIÓN is checked in every region,
                       so nothing is subtracted or estimated.
  country_of_birth     "NACIDOS EN ESPAÑA" + every foreign country of birth (table 04006, all nationalities).
The same two variables as the 2001 census (espana/ine_censo2001_timeline) and the later register series.
Categories = the countries as INE publishes them; the group rows (upper case: continents, EU aggregates, totals) are
not categories, except the leaves "Españoles", "NACIDOS EN ESPAÑA" and "APÁTRIDAS". Countries INE leaves empty in 2000
are skipped. INE's series tables differ from each other by a few persons (the countries add up to between 8 fewer
and 1 more than the published total of a region, and Españoles + Extranjeros to 1 more than the total of Spain);
every difference is checked to be at most TOLERANCE persons and the shares are taken over the sum of the published
categories.

Levels: NUTS 0 (Spain = "Total Nacional"), NUTS 2 (autonomous communities and cities, rows CAxx) and NUTS 3
(provinces). Geography as transform_ine_spain_censo2001_timeline.py: province code -> NUTS 3 from the Eurostat
LAU 2024 - NUTS 2024 correspondence (the island provinces 07, 35 and 38 are several NUTS 3 units and get no NUTS 3
rows); a community is the NUTS 2 region of its provinces (its provinces' populations add up to its own); the
single-province communities have one row for community and province, matched by name to the NUTS catalogue.
Provinces and communities have not changed since 2000. No municipal level (INE's 2000 municipal tables give only
continents). Every other region of the levels used gets 'no data'.

English labels: the English name already used for the same Spanish category by the other INE Spain sources in
config/categories.yaml, else INE's English edition of the same table (same order, figures checked identical) with
the fixes of EN_FIXES where that edition misspells a name.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_ine_spain_censo2001_timeline as c2001  # noqa: E402
import transform_ine_spain_ecp as ecp  # noqa: E402

SOURCE_ID = "espana/ine_padron2000_timeline"
RAW = schema.RAW_DIR / "espana" / "ine_padron2000_timeline"
OUT = schema.PROCESSED_DIR / "espana_ine_padron2000_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "espana_ine_padron2000_timeline.labels_en.json"
YEAR = 2000
BOUNDARY = "NUTS2024"
LAYER = "culture"
TABLES = ("04004", "04005", "04006")
# INE's series tables are not exactly consistent with each other: parts and totals may differ by a few persons.
TOLERANCE = 10
# Upper-case rows that are categories (every other upper-case row is a total or a group of countries).
SPANIARDS, BORN_IN_SPAIN, STATELESS = "Españoles", "NACIDOS EN ESPAÑA", "APÁTRIDAS"
EN_FIXES = {
    SPANIARDS: "Spanish", BORN_IN_SPAIN: "Spain", STATELESS: "Stateless",
    "Green Cape": "Cape Verde", "Kenia": "Kenya", "Kazajstan": "Kazakhstan", "Arabia Saudi": "Saudi Arabia",
    "Moldavia": "Moldova", "The Netherlands": "Netherlands", "The Slovak Republic": "Slovakia",
    "Serbia and Montenegro(former Yugoslavia)": "Serbia and Montenegro (former Yugoslavia)",
    "Democratic Republic of Congo": "Democratic Republic of the Congo", "South Korea": "Korea",
}


def have_raw() -> bool:
    return all((RAW / f"{t}_{lang}.px.gz").is_file() for t in TABLES for lang in ("es", "en"))


def read_px(path: Path) -> tuple[list[str], dict[str, list[str]], dict[str, list[str]], np.ndarray]:
    """(dimensions in storage order, VALUES per dimension, CODES per dimension, data cube; '..' = NaN)."""
    text = gzip.decompress(path.read_bytes()).decode("cp1252")
    head, data = text.split("DATA=", 1)
    keys = {}
    for m in re.finditer(r'^([A-Z-]+)(?:\("([^"]*)"\))?=(.*?);\s*$', head, re.M | re.S):
        keys.setdefault((m.group(1), m.group(2)), re.findall(r'"([^"]*)"', re.sub(r'"\s*\n\s*"', "", m.group(3))))
    dims = keys[("STUB", None)] + keys[("HEADING", None)]
    values = {d: keys[("VALUES", d)] for d in dims}
    codes = {d: keys[("CODES", d)] for d in dims if ("CODES", d) in keys}
    nums = np.array([float(x) if x[0] != '"' else np.nan for x in data.replace(";", " ").split()])
    shape = [len(values[d]) for d in dims]
    if nums.size != int(np.prod(shape)):
        raise ValueError(f"{path.name}: {nums.size} cells, expected {shape}")
    return dims, values, codes, nums.reshape(shape)


def table(name: str, fixed: dict[int, int]) -> tuple[pd.DataFrame, list[str]]:
    """Year 2000, both sexes of a table as a frame (index = region code, columns = the category dimension) and the
    English labels of the columns. `fixed` = position of the category dimension and any dimension index to pin."""
    dims, values, codes, cube = read_px(RAW / f"{name}_es.px.gz")
    dims_en, values_en, codes_en, cube_en = read_px(RAW / f"{name}_en.px.gz")
    if cube.shape != cube_en.shape or not np.array_equal(cube, cube_en, equal_nan=True):
        raise ValueError(f"{name}: Spanish and English editions differ")
    geo = next(k for k, d in enumerate(dims) if d in codes)
    sex, period = len(dims) - 2, len(dims) - 1
    if values[dims[sex]][0] != "Ambos sexos" or str(YEAR) not in values[dims[period]]:
        raise ValueError(f"{name}: unexpected sex / period dimensions")
    index = [slice(None)] * len(dims)
    index[sex], index[period] = 0, values[dims[period]].index(str(YEAR))
    cat = fixed["category"]
    for k, v in fixed.items():
        if k != "category":
            index[k] = v
    sub = cube[tuple(index)]
    if geo > cat:
        sub = sub.T
    wide = pd.DataFrame(sub, index=codes[dims[geo]], columns=values[dims[cat]])
    return wide, values_en[dims_en[cat]]


def leaves(columns: list[str], keep: set[str]) -> list[str]:
    return [c for c in columns if c in keep or c != c.upper() and not c.startswith("UE(")]


def community_nuts2(total: pd.Series, comms: list[str], provs: list[str], prov_nuts2: dict[str, str],
                    names: dict[str, str], nuts: pd.DataFrame) -> dict[str, str]:
    """Community code -> NUTS 2. Communities with province rows: the NUTS 2 region whose provinces add up to the
    community's published population. Single-province communities (one row, no province code): by name against the
    NUTS catalogue ("Asturias, Principado de" = "Principado de Asturias"; "Ceuta" = "Ciudad de Ceuta")."""
    n2 = total[provs].groupby(pd.Index(provs).map(prov_nuts2)).sum()
    catalogue = {r["name"].strip().casefold(): r["region_id"] for _, r in nuts[nuts["level"] == "NUTS2"].iterrows()
                 if r["region_id"].startswith("ES")}
    out = {}
    for code in comms:
        hit = [n for n, v in n2.items() if abs(v - total[code]) <= TOLERANCE]
        if not hit:
            name = re.sub(r"^\d+ ", "", names[code])
            name = " ".join(reversed(name.split(", "))).casefold()
            hit = [rid for k, rid in catalogue.items() if k in (name, f"ciudad de {name}") and rid not in n2.index]
        if len(hit) != 1:
            raise ValueError(f"community {code} {names[code]} matches NUTS 2 {hit}")
        out[code] = hit[0]
    if len(set(out.values())) != len(comms):
        raise ValueError("two communities on one NUTS 2 region")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    prov_nuts3, nuts = ecp.geography()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("ES_")]
    prov_nuts2 = dict(zip(lau["lau_id"].str[3:5], lau["nuts3"].str[:4]))
    known = c2001.known_english()
    n3s = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("ES")].groupby(
        nuts["region_id"].str[:4])["region_id"].apply(list).to_dict()
    dims, values, codes, _ = read_px(RAW / "04004_es.px.gz")
    names = dict(zip(codes[dims[0]], values[dims[0]]))

    pop, pop_en = table("04004", {"category": 1})               # dims: region, Españoles/Extranjeros, sex, period
    foreign, foreign_en = table("04005", {"category": 0})       # dims: nationality, region, sex, period
    birth, birth_en = table("04006", {"category": 1, 2: 0})     # dims: region, country, nationality (TOTAL), sex, period
    total = pop["TOTAL POBLACIÓN"]
    if list(pop.index) != list(foreign.index) or list(pop.index) != list(birth.index):
        raise ValueError("the three tables list different regions")
    if (pop[SPANIARDS] + pop["Extranjeros"] - total).abs().max() > TOLERANCE or \
            (foreign["TOTAL EXTRANJEROS"] - pop["Extranjeros"]).abs().max() or \
            (birth["TOTAL POBLACIÓN"] - total).abs().max():
        raise ValueError("totals differ between the tables")

    nat_cols = leaves(list(foreign.columns), {STATELESS})
    birth_cols = leaves(list(birth.columns), {BORN_IN_SPAIN})
    frames = {
        "citizenship_country": pd.concat([pop[[SPANIARDS]], foreign[nat_cols]], axis=1),
        "country_of_birth": birth[birth_cols],
    }
    english = {
        "citizenship_country": {SPANIARDS: SPANIARDS, **dict(zip(foreign.columns, foreign_en))},
        "country_of_birth": dict(zip(birth.columns, birth_en)),
    }
    rows, labels = [], {}
    for variable, wide in frames.items():
        wide = wide.dropna(axis=1, how="all").fillna(0.0)       # countries INE leaves empty in 2000
        bad = (wide.sum(axis=1) - total).abs()
        if bad.max() > TOLERANCE:
            raise ValueError(f"{variable}: categories do not add up to the population in "
                             f"{list(bad[bad > TOLERANCE].index)}")
        cats = [c for c in wide.columns if wide[c].sum() > 0]
        labels[variable] = {c: known.get(c, EN_FIXES.get(c, EN_FIXES.get(english[variable][c], english[variable][c])))
                            for c in cats}
        comm = wide[wide.index.str.startswith("CA") & (wide.index != "CA00")]
        prov = wide[~wide.index.str.startswith("CA")]
        comm_nuts2 = community_nuts2(total, list(comm.index), list(prov.index), prov_nuts2, names, nuts)
        # single-province communities have one row for both: it is also the province when that is one NUTS 3 unit
        single = {code: n3s[n2][0] for code, n2 in comm_nuts2.items()
                  if n2 not in set(prov.index.map(prov_nuts2)) and len(n3s[n2]) == 1}
        if len(prov) + len(single) + 1 != 52 or len(comm) != 19:      # + Illes Balears (several NUTS 3 units)
            raise ValueError(f"{variable}: {len(prov)} province rows, {len(single)} single, {len(comm)} communities")
        parts = [("NUTS0", wide.loc[["CA00"]].rename(index={"CA00": "ES"})),
                 ("NUTS2", comm.rename(index=comm_nuts2)),
                 ("NUTS3", pd.concat([prov.loc[[k for k in prov.index if k in prov_nuts3]].rename(index=prov_nuts3),
                                      comm.loc[list(single)].rename(index=single)]))]
        for level, frame in parts:
            for rid, s in frame.iterrows():
                s = s[s > 0]
                tot = s.sum()
                rows += [dict(region_id=rid, level=level, boundary_version=BOUNDARY, year=YEAR, layer=LAYER,
                              variable=variable, category=k, value=float(v), share=v / tot, source_id=SOURCE_ID)
                         for k, v in s.items()]
    covered = {(r["level"], r["variable"], r["region_id"]) for r in rows}
    for variable in frames:
        for lv in ("NUTS0", "NUTS2", "NUTS3"):
            rows += [dict(region_id=rid, level=lv, boundary_version=BOUNDARY, year=YEAR, layer=LAYER,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in nuts.loc[nuts["level"] == lv, "region_id"] if (lv, variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by level", d.drop_duplicates(["level", "region_id"]).groupby("level").size()
          .to_dict(), "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
