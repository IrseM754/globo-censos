"""Lithuania, Population and Housing Censuses 2001 and 2011 (download_lsd_lithuania_census_timeline.py) -> common
format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/lietuva/lsd_census_timeline/*.xml
Writes  data/processed/lietuva_lsd_census_timeline.parquet (parquet: the LAU "no data" rows of all Europe make a CSV ~90 MB) and the .labels_en.json sidecar

Dataflows (sex = total; years 2001 and 2011):
  S3R778_GBS010503    ethnicity, whole country, extended list   -> culture/ethnicity           NUTS 0
  S3R778_GBS010302    ethnicity x mother tongue by territory    -> culture/ethnicity           NUTS 2, NUTS 3, LAU
                      (mother tongue = total)                   -> language/mother_tongue      all levels
                      (ethnicity = total)
  S3R778_GBS010306_1  religion by territory                     -> religion/religion           all levels
  S3R778_GBS010105    citizenship by territory                  -> culture/citizenship_country NUTS 2, NUTS 3, LAU
  S3R778_GBS010104    place of birth by territory               -> culture/country_of_birth    NUTS 2, NUTS 3, LAU
Citizenship and country of birth of the whole country in 2001 and 2011 are already in the population register
timeline (lietuva/lsd_register_timeline, 1 January): the census adds only the sub-national levels.

Partitions (item `TOT` = total; the items listed in EXCLUDED are subtotals of other items and are left out, checked by
the exact partition): citizenship `PIL1` (= the single citizenships listed), place of birth `FOR` (= the foreign
countries listed + "Country not indicated") and `M`/`K` (urban/rural areas of Lithuania, = `LT`).
`category` = Lithuanian label as published; English label of the same code (codelist) in the sidecar, with the errata
of transform_lsd_lithuania.EN_FIXES. Cells flagged `nebuvo` (category not applicable) = 0; `konfidencialus` ->
residual "Not published (confidential)" = published total - published items. Otherwise the items must add up exactly
to the published total.

Geography: same territory codelist and mapping as the 2021 census (transform_lsd_lithuania.territories): country ->
NUTS0 LT, LT01/LT02 -> NUTS2, the 10 counties -> NUTS3, the 60 municipalities -> LAU 2024. The census tables give 2001
and 2011 in the administrative territories in force since 2000 (the same 60 municipalities and 10 counties). Every other
region of those levels gets 'no data' for each (variable, year).
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_lsd_lithuania as base  # noqa: E402

SOURCE_ID = "lietuva/lsd_census_timeline"
RAW = schema.RAW_DIR / "lietuva" / "lsd_census_timeline"
OUT = schema.PROCESSED_DIR / "lietuva_lsd_census_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "lietuva_lsd_census_timeline.labels_en.json"
YEARS = ("2001", "2011")
TERR, TOTAL, COUNTRY = base.TERR, base.TOTAL, base.COUNTRY
SUBNATIONAL = frozenset({"NUTS2", "NUTS3", "LAU"})
ALL = frozenset({"NUTS0"}) | SUBNATIONAL
# (dataflow, structure, layer, variable, category dimension, fixed dimensions, levels used)
TABLES = [
    ("S3R778_GBS010503", "GBS010503", "culture", "ethnicity", "GBS_tautybe_05", {}, frozenset({"NUTS0"})),
    ("S3R778_GBS010302", "GBS010302", "culture", "ethnicity", "GBS_TAUTYBE2_0301",
     {"Lytis": "0", "GBS_kalbos_302": TOTAL}, SUBNATIONAL),
    ("S3R778_GBS010302", "GBS010302", "language", "mother_tongue", "GBS_kalbos_302",
     {"Lytis": "0", "GBS_TAUTYBE2_0301": TOTAL}, ALL),
    ("S3R778_GBS010306_1", "GBS010306_1", "religion", "religion", "GBS_religija_06", {}, ALL),
    ("S3R778_GBS010105", "GBS010105", "culture", "citizenship_country", "gbs_pil2", {"Lytis": "0"}, SUBNATIONAL),
    ("S3R778_GBS010104", "GBS010104", "culture", "country_of_birth", "GBS_GIM_VIETA_104", {"Lytis": "0"},
     SUBNATIONAL),
]
EXCLUDED = {"gbs_pil2": {"PIL1"}, "GBS_GIM_VIETA_104": {"FOR", "M", "K"}}
GAP_LEVELS = base.GAP_LEVELS


def have_raw() -> bool:
    return all((RAW / f"{flow}.data.xml").is_file() and (RAW / f"{dsd}.structure.xml").is_file()
               for flow, dsd, *_ in TABLES)


def cells(flow: str, cat: str, fixed: dict) -> dict:
    """{year: {territory: {category code: (value, status)}}}."""
    out: dict = defaultdict(lambda: defaultdict(dict))
    for key, value, status in base.observations(RAW / f"{flow}.data.xml"):
        if key.get("LAIKOTARPIS") not in YEARS or any(key.get(d) != v for d, v in fixed.items()):
            continue
        terr = key.get(TERR, COUNTRY)
        if key[cat] in out[key["LAIKOTARPIS"]][terr]:
            raise ValueError(f"{flow} {terr} {key[cat]}: duplicate observation")
        out[key["LAIKOTARPIS"]][terr][key[cat]] = (value, status)
    return out


def partition(where: str, vals: dict, excluded: set) -> tuple[list[tuple[str, float]], float] | None:
    total, _ = vals.get(TOTAL, (None, None))
    if total is None:
        return None
    out, confidential = [], False
    for code, (value, status) in vals.items():
        if code == TOTAL or code in excluded:
            continue
        if value is None:
            if status == "nebuvo":
                continue
            if status != "konfidencialus":
                raise ValueError(f"{where} {code}: no value, status {status!r}")
            confidential = True
            continue
        out.append((code, value))
    residual = total - sum(v for _, v in out)
    if confidential:
        if residual < 0:
            return None
        if residual:
            out.append((schema.NOT_PUBLISHED_CONFIDENTIAL, residual))
    elif residual:
        raise ValueError(f"{where}: items differ from the total by {residual}")
    return out, total


def transform() -> tuple[pd.DataFrame, dict]:
    reg = base.catalog()
    lau_nuts = base.lau_to_nuts3()
    labels: dict = {}
    rows, totals = [], defaultdict(dict)
    done = set()
    for flow, dsd, layer, variable, cat, fixed, levels in TABLES:
        cls = base.codelists(RAW / f"{dsd}.structure.xml")
        names = cls[cat]
        terr = base.territories(cls[TERR], reg, lau_nuts) if TERR in cls else {COUNTRY: ("LT", "NUTS0", "NUTS2024")}
        data = cells(flow, cat, fixed)
        if set(data) != set(YEARS):
            raise ValueError(f"{flow}: years {sorted(data)}")
        for year in YEARS:
            d = data[year]
            totals[year][f"{flow}/{variable}"] = d[COUNTRY][TOTAL][0]
            for code, (rid, lvl, bv) in terr.items():
                if lvl not in levels:
                    continue
                res = partition(f"{flow} {year} {code}", d[code], EXCLUDED.get(cat, set()))
                if res is None:
                    continue
                part, total = res
                for c, value in part:
                    if c == schema.NOT_PUBLISHED_CONFIDENTIAL:
                        category = c
                        labels.setdefault(variable, {})[c] = c
                    else:
                        category = names[c]["lt"]
                        labels.setdefault(variable, {})[category] = base.EN_FIXES.get((cat, c),
                                                                                      names[c].get("en") or category)
                    if value:
                        rows.append(dict(region_id=rid, level=lvl, boundary_version=bv, year=int(year), layer=layer,
                                         variable=variable, category=category, value=value, share=value / total,
                                         source_id=SOURCE_ID))
            done.add((layer, variable, levels))
    for year, t in totals.items():
        if len(set(t.values())) != 1:
            raise ValueError(f"{year}: country totals differ between tables: {t}")
    covered = {(r["layer"], r["variable"], r["year"], r["region_id"]) for r in rows}
    variables = {(t[2], t[3]) for t in TABLES}
    gaps = []
    for layer, variable in sorted(variables):
        for year in map(int, YEARS):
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
