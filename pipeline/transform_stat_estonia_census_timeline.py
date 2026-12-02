"""Estonia, Population and Housing Censuses 2000 and 2011 (Statistics Estonia comparative tables RLV*,
download_stat_estonia_census_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/estonia/stat_census_timeline/*.json
Writes  data/processed/estonia_stat_census_timeline.parquet (parquet: the LAU "no data" rows of all Europe make a CSV ~90 MB) and the .labels_en.json sidecar

Tables (sex, age group and dwelling = total):
  RLV452  religion, persons aged 15+   -> religion/religion            2000, 2011  NUTS0/NUTS2, NUTS3, county, LAU
  RLV801  ethnic nationality (4 items) -> culture/ethnicity            2011        county
  RLV428  ethnic nationality           -> culture/ethnicity            2000, 2011  NUTS0/NUTS2
  RLV431  mother tongue                -> language/mother_tongue       2000, 2011  NUTS0/NUTS2
  RLV421  citizenship (by country)     -> culture/citizenship_country  2000, 2011  NUTS0/NUTS2
  RLV501  country of birth             -> culture/country_of_birth     2000, 2011  NUTS0/NUTS2
No population-register or census figure of the project covers Estonia in 2000 or 2011 (the register timeline starts
in 2021), so nothing here duplicates another source.

`category` = Estonian label as published (leading hierarchy dots removed); English label of the same code in the
sidecar. The first item is the total. Items excluded from the partition (subtotals of other items): religion "Feels an
affiliation to a religion" (= the denominations under it); citizenship "Foreign citizenship" and the continent
groups; country of birth "Foreign country" and the continent groups (a group = a top-level item followed by
`..`-indented items). In 2000 the citizenship table publishes only some countries ("." for the others, which are
counted in "Other country (2000 only)"): suppressed cells are skipped and the partition must still add up exactly.
Every partition must add up exactly to the published total; share = value / total.

Geography: the comparative tables give the 2000 and 2011 figures in today's administrative division (2017 reform),
so the mapping of the 2021 census applies unchanged (transform_stat_estonia.regions): whole country -> NUTS0 EE and
NUTS2 EE00; NUTS 3 2021 rows as published; the 15 counties -> EHAK2017 `EE_00CC`; the 79 municipalities -> LAU 2024
(names checked; four EHAK codes revised after 2021 matched by identical name). Every other region of those levels
gets 'no data' for each (variable, year).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_stat_estonia as base  # noqa: E402

SOURCE_ID = "estonia/stat_census_timeline"
RAW = schema.RAW_DIR / "estonia" / "stat_census_timeline"
OUT = schema.PROCESSED_DIR / "estonia_stat_census_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "estonia_stat_census_timeline.labels_en.json"
YEARS = ("2000", "2011")
RESIDENCE, YEAR_DIM = base.RESIDENCE, "Aasta"
COUNTRY = frozenset({"NUTS0"})
# table -> (layer, variable, category dimension, English labels excluded, exclude continent groups, levels)
TABLES = {
    "RLV452": ("religion", "religion", "Usk", {"Feels an affiliation to a religion"}, False,
               frozenset({"NUTS0", "NUTS3", "county", "LAU"})),
    "RLV801": ("culture", "ethnicity", "Rahvus", set(), False, frozenset({"county"})),
    "RLV428": ("culture", "ethnicity", "Rahvus", set(), False, COUNTRY),
    "RLV431": ("language", "mother_tongue", "Emakeel", set(), False, COUNTRY),
    "RLV421": ("culture", "citizenship_country", "Kodakondsus", {"Foreign citizenship"}, True, COUNTRY),
    "RLV501": ("culture", "country_of_birth", "Sünniriik", {"Foreign country"}, True, COUNTRY),
}
GAP_LEVELS = base.GAP_LEVELS


def have_raw() -> bool:
    return all((RAW / f"{t}.{lang}.json").is_file() for t in TABLES for lang in ("en", "et"))


def cube(js: dict, cat: str) -> dict:
    """{(year label, residence code or None, category code): value}; every other dimension has 1 item."""
    ids, sizes = js["id"], js["size"]
    for d, n in zip(ids, sizes):
        if d not in (cat, RESIDENCE, YEAR_DIM) and n != 1:
            raise ValueError(f"dimension {d} is not fixed to one item")
    strides, s = {}, 1
    for d, n in zip(reversed(ids), reversed(sizes)):
        strides[d] = s
        s *= n
    years = js["dimension"][YEAR_DIM]["category"]
    res = js["dimension"][RESIDENCE]["category"]["index"] if RESIDENCE in ids else {None: 0}
    out = {}
    for yc, yp in years["index"].items():
        for r, rp in res.items():
            for c, cp in js["dimension"][cat]["category"]["index"].items():
                pos = yp * strides[YEAR_DIM] + cp * strides[cat] + (rp * strides[RESIDENCE] if r else 0)
                out[(years["label"][yc], r, c)] = js["value"][pos]
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = base.catalog()
    ee = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("EE_")]
    lau = {rid: base.clean(name) for rid, name in zip(ee["region_id"], ee["name"])}
    counties = set(reg.loc[reg["boundary_version"] == "EHAK2017", "region_id"])
    labels: dict = {}
    rows, totals = [], {}
    for tid, (layer, variable, cat, excluded, groups, levels) in TABLES.items():
        en, et = base.load(RAW / f"{tid}.en.json"), base.load(RAW / f"{tid}.et.json")
        if en["value"] != et["value"]:
            raise ValueError(f"{tid}: en and et extracts differ")
        lab_en = en["dimension"][cat]["category"]["label"]
        lab_et = et["dimension"][cat]["category"]["label"]
        items = base.ordered(en, cat)
        total_code = items[0]
        if "total" not in lab_en[total_code].lower():
            raise ValueError(f"{tid}: first item is not the total")
        drop = {c for c in items if base.clean(lab_en[c]) in excluded}
        if len(drop) != len(excluded):
            raise ValueError(f"{tid}: excluded items not found: {excluded}")
        if groups:
            drop |= {c for c, nxt in zip(items[1:], items[2:])
                     if not lab_en[c].startswith("..") and lab_en[nxt].startswith("..")}
        kept = [c for c in items[1:] if c not in drop]
        data = cube(et, cat)
        targets: dict = {}
        if RESIDENCE in et["id"]:
            residence = et["dimension"][RESIDENCE]["category"]["label"]
            if "NUTS0" in levels:
                targets[base.COUNTRY_CODE] = list(base.COUNTRY_REGIONS.items())
            for code, (rid, lv, bv) in base.regions(residence, lau, {}, counties, levels).items():
                targets[code] = [(rid, (lv, bv))]
        else:
            targets[None] = list(base.COUNTRY_REGIONS.items())
        years = sorted({y for y, _, _ in data})
        if not set(years) <= set(YEARS):
            raise ValueError(f"{tid}: unexpected years {years}")
        for year in years:
            for code, tgts in targets.items():
                total = data[(year, code, total_code)]
                if code in (None, base.COUNTRY_CODE):
                    totals[(tid, year)] = total
                vals = {c: data[(year, code, c)] for c in kept}
                published = sum(v for v in vals.values() if v is not None)
                if total is None or published != total:
                    raise ValueError(f"{tid} {year} {code}: items {published} != total {total}")
                for c, v in vals.items():
                    if not v:
                        continue
                    category = base.clean(lab_et[c])
                    labels.setdefault(variable, {})[category] = base.clean(lab_en[c])
                    for rid, (lv, bv) in tgts:
                        rows.append(dict(region_id=rid, level=lv, boundary_version=bv, year=int(year), layer=layer,
                                         variable=variable, category=category, value=v, share=v / total,
                                         source_id=SOURCE_ID))
    for year in YEARS:
        t = {k: v for k, v in totals.items() if k[1] == year and k[0] != "RLV452"}
        if len(set(t.values())) != 1:
            raise ValueError(f"{year}: country totals differ between tables: {t}")
    covered = {(r["layer"], r["variable"], r["year"], r["region_id"]) for r in rows}
    published_years = {(r["layer"], r["variable"], r["year"]) for r in rows}
    gaps = []
    for layer, variable, year in sorted(published_years):
        for (bv, lv), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lv) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lv, boundary_version=bv, year=year, layer=layer,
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
