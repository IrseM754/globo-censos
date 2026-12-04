"""Estonia population register statistics (Statistics Estonia, population on 1 January of the latest year)
-> common format.

Reads   data/raw/estonia/stat_register/{RV0222U,RV066,RV068,RV069U}.{en,et}.json   (download_stat_estonia_register.py)
Writes  data/processed/estonia_stat_register.parquet and the .labels_en.json sidecar

QUESTIONS.md Q48/Q58: the newest official figure wins at every level where it is published; a register figure is never
spread over smaller units. Tables and levels:

  RV0222U ethnic nationality     -> culture/ethnicity            whole country (NUTS0 EE, NUTS2 EE00) and 15 counties
  RV066   citizenship by country -> culture/citizenship_country  whole country only
  RV068   citizenship, 9 items   -> culture/citizenship          whole country, 5 NUTS 3 regions, 15 counties and the
                                                                 79 municipalities (LAU 2024)
  RV069U  country of birth       -> culture/country_of_birth     whole country and 15 counties

so the 2021 census (transform_stat_estonia.py) no longer writes ethnicity at country and county level, nor citizenship
or country of birth at all; it keeps ethnicity for NUTS 3 and the municipalities, mother tongue and religion.
Country of birth and citizenship by country at country level also exist in the Eurostat Census 2021 hub (NUTS 2021):
build_dev_geojson.py gives these national ones the "__national" suffix (own modes, never merged).

Categories: `category` = Estonian label as published (leading hierarchy dots removed); English label of the same code
from the English extract -> sidecar. The total item is not a category. Group items with their members listed under
them (hierarchy dots) are not categories either: their members are, plus the explicit residual
"<English group label> (not listed separately)" = group - sum of the listed members (difference of published figures,
as the residuals of QUESTIONS.md Q16 = B) when that difference is positive. In RV066 the members of "Citizenship of
other European country (excl. the European Union)" add up to more than the published group figure (1 Jan 2026: by
1 048) while all the listed countries add up exactly to "Foreign citizenship": no residual is made there and the
partition is checked against the total. Cells published as empty in RV069U ("Not specified" for country of birth)
mean "not applicable" and are skipped. A region whose cells are all empty (RV068: Toila rural municipality,
1 Jan 2026) gets 'no data' (never estimated).

Checks: every whole-country partition adds up exactly to the published total; the sub-national figures of RV068
differ by a few persons from their published totals (apparently statistical disclosure control, as in the 2021 census
tables), so there a partition may differ from its total by at most MAX_PARTITION_DIFF persons and the shares are
value / sum of the published items (sums to 1; same rule as transform_stat_estonia.py). The 15 counties plus "County unknown" add up to the
country (and the 5 NUTS 3 regions plus "County unknown" too, for RV068), category by category.
Every other region of the catalogues of the levels used gets an explicit
'no data' row (validate.py checks full coverage per file).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_stat_estonia as census  # noqa: E402

SOURCE_ID = "estonia/stat_register"
RAW = schema.RAW_DIR / "estonia" / "stat_register"
TABLE = "RV0222U"
OUT = schema.PROCESSED_DIR / "estonia_stat_register.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "estonia_stat_register.labels_en.json"
LAYER, VARIABLE = "culture", "ethnicity"
COUNTY_DIM, CAT_DIM, YEAR_DIM = "Maakond", "Rahvus", "Aasta"
COUNTRY_CODE = "00"
UNKNOWN_COUNTY = "unk"
SUB_ITEMS = {"784", "793"}  # Tallinn, Tartu city (inside Harju and Tartu county)
COUNTRY_REGIONS = [("EE", "NUTS0", "NUTS2024"), ("EE00", "NUTS2", "NUTS2024")]
COUNTY_VERSION = "EHAK2017"
TOTAL, OTHER = "Rahvused kokku", "Muud rahvused"
OTHER_RESIDUAL = "Other ethnic nationalities (not listed separately)"
RESIDUAL_SUFFIX = " (not listed separately)"
# Sub-national figures of RV068 differ by a few persons from their published totals (apparently statistical
# disclosure control, as in the 2021 census tables; the whole-country rows add up exactly): a partition may differ
# from its total by at most MAX_PARTITION_DIFF persons, and shares are taken over the sum of the published items.
MAX_PARTITION_DIFF = 15  # 1 Jan 2026: largest difference 11 (Jõgeva rural municipality); counties and NUTS 3 exact
max_partition_diff = [0]
UNKNOWN_COUNTY_EN = "County unknown"
WHOLE_COUNTRY_EN = "Whole country"
CENSUS_GEO_TABLE = "RL21422"  # its place-of-residence dimension names every NUTS 3 region, county and municipality

# table -> (variable, category dimension, place dimension or None, {dimension: required single English label},
#           English labels of top-level sums that are not categories)
TABLES = {
    # "Foreign citizenship" = the sum of the continent groups that follow it at the same level.
    "RV066": ("citizenship_country", "Kodakondsus", None, {}, {"Foreign citizenship"}),
    "RV068": ("citizenship", "Kodakondsus", "Elukoht", {}, set()),
    "RV069U": ("country_of_birth", "Riik", "Maakond", {"Sünniriik/Kodakondsus": "Country of birth"}, set()),
}
GAP_LEVELS = {
    "citizenship_country": [("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2")],
    "citizenship": [("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU"),
                    ("EHAK2017", "county")],
    "country_of_birth": [("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("EHAK2017", "county")],
}


def clean(s) -> str:
    return " ".join(str(s).split()).lstrip(".").strip()


def load(lang: str, table: str | None = None) -> dict:
    # TABLE is read at call time: the timeline transform points it at the closed series RV0222
    return json.loads((RAW / f"{table or TABLE}.{lang}.json").read_text(encoding="utf-8-sig"))


def ordered(js: dict, dim: str) -> list[str]:
    idx = js["dimension"][dim]["category"]["index"]
    return sorted(idx, key=idx.get)


# ----- RV0222U ethnicity -----

def table() -> tuple[int, dict[str, dict[str, int]], dict[str, str], dict[str, str], list[str]]:
    """(year, {county code: {category code: value}}, et labels, en labels, category codes in order)."""
    en, et = load("en"), load("et")
    if en["value"] != et["value"] or en["id"] != et["id"]:
        raise ValueError("en and et extracts differ")
    sizes = dict(zip(et["id"], et["size"]))
    if any(n != 1 for d, n in sizes.items() if d not in (COUNTY_DIM, CAT_DIM)):
        raise ValueError(f"unexpected dimensions {sizes}")
    if et["id"][-2:] != [COUNTY_DIM, CAT_DIM]:
        raise ValueError(f"unexpected dimension order {et['id']}")
    year = int(ordered(et, YEAR_DIM)[0])
    counties, cats = ordered(et, COUNTY_DIM), ordered(et, CAT_DIM)
    vals = et["value"]
    data = {c: {k: vals[i * len(cats) + j] for j, k in enumerate(cats)} for i, c in enumerate(counties)}
    lab_et = {k: clean(v) for k, v in et["dimension"][CAT_DIM]["category"]["label"].items()}
    lab_en = {k: clean(v) for k, v in en["dimension"][CAT_DIM]["category"]["label"].items()}
    return year, data, lab_et, lab_en, cats


def county_ids() -> dict[str, str]:
    with (schema.BOUNDARIES_DIR / f"{COUNTY_VERSION}.regions.csv").open(encoding="utf-8") as fh:
        ids = {r["region_id"] for r in csv.DictReader(fh)}
    if len(ids) != 15:
        raise ValueError(f"expected 15 counties in {COUNTY_VERSION}, got {len(ids)}")
    return {rid.removeprefix("EE_00"): rid for rid in ids}


def transform_ethnicity() -> tuple[list[dict], dict, int, int]:
    year, data, lab_et, lab_en, cats = table()
    by_label = {lab_et[k]: k for k in cats}
    total, other = by_label[TOTAL], by_label[OTHER]
    raw_et = load("et")["dimension"][CAT_DIM]["category"]["label"]
    listed = [k for k in cats if str(raw_et[k]).startswith("..")]
    top = [k for k in cats if k not in listed and k not in (total, other)]
    if len(listed) != 11 or other != cats[cats.index(listed[0]) - 1]:
        raise ValueError(f"unexpected hierarchy: listed {listed}, other {other}")

    ids = county_ids()
    codes = [c for c in data if c not in SUB_ITEMS | {COUNTRY_CODE, UNKNOWN_COUNTY}]
    if sorted(codes) != sorted(ids):
        raise ValueError(f"counties {sorted(codes)} != catalog {sorted(ids)}")
    for k in cats:
        s = sum(data[c][k] for c in codes) + data[UNKNOWN_COUNTY][k]
        if s != data[COUNTRY_CODE][k]:
            raise ValueError(f"category {lab_et[k]}: counties + unknown {s} != country {data[COUNTRY_CODE][k]}")

    targets = [(COUNTRY_CODE, rid, lv, bv) for rid, lv, bv in COUNTRY_REGIONS]
    targets += [(c, ids[c], "county", COUNTY_VERSION) for c in codes]
    rows, labels, max_residual = [], {}, 0
    for code, rid, lv, bv in targets:
        v = data[code]
        residual = v[other] - sum(v[k] for k in listed)
        if residual < 0:
            raise ValueError(f"{rid}: listed nationalities exceed '{OTHER}'")
        max_residual = max(max_residual, residual)
        items = [(lab_et[k], lab_en[k], v[k]) for k in top[:2] + listed]
        items.append((OTHER_RESIDUAL, OTHER_RESIDUAL, residual))
        items += [(lab_et[k], lab_en[k], v[k]) for k in top[2:]]
        if sum(x for _, _, x in items) != v[total]:
            raise ValueError(f"{rid}: partition does not add up to the total")
        for cat, cat_en, value in items:
            if not value:
                continue
            labels[cat] = cat_en
            rows.append(dict(region_id=rid, level=lv, boundary_version=bv, year=year, layer=LAYER,
                             variable=VARIABLE, category=cat, value=value, share=value / v[total],
                             source_id=SOURCE_ID))
    return rows, labels, max_residual, year


# ----- RV066 / RV068 / RV069U citizenship and country of birth -----

def geography() -> dict[str, tuple[str, str, str]]:
    """{English place label (lower case): (region_id, level, boundary_version)} for the NUTS 3 regions, counties and
    municipalities, from the census place-of-residence dimension (same names as the register tables; the census
    transform matches each municipality to LAU 2024 by EHAK code and checks its name)."""
    meta = {lang: json.loads((census.RAW / f"{CENSUS_GEO_TABLE}.meta.{lang}.json").read_text(encoding="utf-8-sig"))
            for lang in ("en", "et")}
    dims = {lang: next(v for v in m["variables"] if v["code"] == census.RESIDENCE) for lang, m in meta.items()}
    residence = dict(zip(dims["et"]["values"], dims["et"]["valueTexts"]))
    reg = census.catalog()
    ee = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("EE_")]
    lau = {rid: clean(name) for rid, name in zip(ee["region_id"], ee["name"])}
    counties = set(reg.loc[reg["boundary_version"] == COUNTY_VERSION, "region_id"])
    by_code = census.regions(residence, lau, {}, counties)
    out = {}
    for code, label in zip(dims["en"]["values"], dims["en"]["valueTexts"]):
        if code in by_code:
            key = clean(label).lower()
            if key in out:
                raise ValueError(f"place name {key!r} is not unique")
            out[key] = by_code[code]
    return out


def read_cells(table_id: str) -> tuple[int, dict[str, dict[str, int | None]], list[str], dict, dict, dict, dict]:
    """(year, {place code: {category code: value}}, category codes, et labels, en labels, raw et labels,
    {place code: English label}) for one table; the whole-country table gets the single place 'country'."""
    _, cat_dim, place_dim, fixed, _ = TABLES[table_id]
    en, et = load("en", table_id), load("et", table_id)
    if en["value"] != et["value"] or en["id"] != et["id"] or en["size"] != et["size"]:
        raise ValueError(f"{table_id}: en and et extracts differ")
    ids, sizes = en["id"], en["size"]
    pos = {d: dict(zip(ordered(en, d), range(n))) for d, n in zip(ids, sizes)}
    for d, n in zip(ids, sizes):
        if d in fixed:
            lab = en["dimension"][d]["category"]["label"]
            pos[d] = {k: p for k, p in pos[d].items() if lab[k] == fixed[d]}
            if len(pos[d]) != 1:
                raise ValueError(f"{table_id}: no single '{fixed[d]}' in {d}")
        elif d not in (cat_dim, place_dim) and n != 1:
            raise ValueError(f"{table_id}: dimension {d} has {n} values")
    strides, s = {}, 1
    for d, n in reversed(list(zip(ids, sizes))):
        strides[d] = s
        s *= n
    base = sum(next(iter(pos[d].values())) * strides[d] for d in ids if d not in (cat_dim, place_dim))
    cats = ordered(en, cat_dim)
    places = ordered(en, place_dim) if place_dim else ["country"]
    data = {}
    for p in places:
        off = base + (pos[place_dim][p] * strides[place_dim] if place_dim else 0)
        data[p] = {c: en["value"][off + pos[cat_dim][c] * strides[cat_dim]] for c in cats}
    place_en = ({p: clean(en["dimension"][place_dim]["category"]["label"][p]) for p in places} if place_dim
                else {"country": WHOLE_COUNTRY_EN})
    year = int(ordered(en, YEAR_DIM)[0])
    raw_et = et["dimension"][cat_dim]["category"]["label"]
    lab_et = {k: clean(v) for k, v in raw_et.items()}
    lab_en = {k: clean(v) for k, v in en["dimension"][cat_dim]["category"]["label"].items()}
    return year, data, cats, lab_et, lab_en, raw_et, place_en


def depth(label: str) -> int:
    return (len(label) - len(label.lstrip("."))) // 2


def structure(cats: list[str], raw_et: dict) -> tuple[str, dict[str, list[str]], list[str]]:
    """(total code, {group code: member codes}, leaf codes in order). The first item is the total; an item followed
    by deeper items is a group of them."""
    total, rest = cats[0], cats[1:]
    groups: dict[str, list[str]] = {}
    leaves = []
    for i, k in enumerate(rest):
        d = depth(raw_et[k])
        members = []
        for k2 in rest[i + 1:]:
            if depth(raw_et[k2]) <= d:
                break
            if depth(raw_et[k2]) == d + 1:
                members.append(k2)
        if members:
            groups[k] = members
        else:
            leaves.append(k)
    return total, groups, leaves


def partition(v: dict, total: str, groups: dict, leaves: list[str], lab_et: dict, lab_en: dict,
              tolerance: int) -> list[tuple[str, str, int]] | None:
    """[(category, English label, value)] for one place, or None when all its cells are empty. The items may differ
    from the published total by at most `tolerance` persons (0 for the whole country)."""
    if all(x is None for x in v.values()):
        return None
    items = []
    for k in leaves:
        if v[k]:
            items.append((lab_et[k], lab_en[k], v[k]))
    for g, members in groups.items():
        if any(m in groups for m in members):
            continue  # only the innermost groups get a residual (none of these tables nests deeper)
        residual = (v[g] or 0) - sum(v[m] or 0 for m in members)
        if residual > 0:
            name = lab_en[g] + RESIDUAL_SUFFIX
            items.append((name, name, residual))
    diff = abs(sum(x for _, _, x in items) - v[total])
    max_partition_diff[0] = max(max_partition_diff[0], diff)
    if diff > tolerance:
        raise ValueError(f"partition {sum(x for _, _, x in items)} != total {v[total]}")
    return items


def transform_table(table_id: str, geo: dict) -> tuple[list[dict], dict, int, dict]:
    variable = TABLES[table_id][0]
    year, data, cats, lab_et, lab_en, raw_et, place_en = read_cells(table_id)
    total, groups, leaves = structure(cats, raw_et)
    sums = [k for k in leaves if lab_en[k] in TABLES[table_id][4]]
    if len(sums) != len(TABLES[table_id][4]):
        raise ValueError(f"{table_id}: sum items {TABLES[table_id][4]} not found")
    leaves = [k for k in leaves if k not in sums]
    # Each place -> its regions on the map.
    targets: dict[str, list[tuple[str, str, str]]] = {}
    unknown = None
    country = None
    for p, name in place_en.items():
        if name == WHOLE_COUNTRY_EN:
            country = p
            targets[p] = COUNTRY_REGIONS
        elif name == UNKNOWN_COUNTY_EN:
            unknown = p
        elif name.rstrip("*").lower() in geo:
            targets[p] = [geo[name.rstrip("*").lower()]]
    if country is None:
        raise ValueError(f"{table_id}: no whole-country row")
    # Additivity: counties (+ county unknown) = country; NUTS 3 (+ county unknown) = country.
    for lv in ("county", "NUTS3"):
        parts = [p for p, t in targets.items() if t[0][1] == lv]
        if not parts:
            continue
        for c in cats:
            s = sum(data[p][c] or 0 for p in parts) + ((data[unknown][c] or 0) if unknown else 0)
            if s != (data[country][c] or 0):
                raise ValueError(f"{table_id} {lv} {lab_en[c]}: {s} != country {data[country][c]}")
    rows, labels, empty = [], {}, []
    for p, regs in targets.items():
        items = partition(data[p], total, groups, leaves, lab_et, lab_en,
                          0 if p == country else MAX_PARTITION_DIFF)
        if items is None:
            empty.append(place_en[p])
            continue
        denom = sum(x for _, _, x in items)
        for rid, lv, bv in regs:
            for cat, cat_en, value in items:
                labels[cat] = cat_en
                rows.append(dict(region_id=rid, level=lv, boundary_version=bv, year=year, layer="culture",
                                 variable=variable, category=cat, value=value, share=value / denom,
                                 source_id=SOURCE_ID))
    levels = {}
    for regs in targets.values():
        for _, lv, _ in regs:
            levels[lv] = levels.get(lv, 0) + 1
    return rows, labels, year, {"levels": levels, "empty": empty}


def transform() -> tuple[pd.DataFrame, dict, int, dict]:
    rows, eth_labels, max_residual, eth_year = transform_ethnicity()
    labels = {VARIABLE: eth_labels}
    years = {VARIABLE: eth_year}
    info = {}
    geo = geography()
    for tid in TABLES:
        r, lab, year, inf = transform_table(tid, geo)
        variable = TABLES[tid][0]
        rows += r
        labels[variable] = lab
        years[variable] = year
        info[tid] = inf
    # Every other region of the levels used is an explicit 'no data' (validate.py: full catalogue coverage).
    reg = census.catalog()
    gap_levels = {VARIABLE: [("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2")], **GAP_LEVELS}
    covered = {(r["variable"], r["region_id"]) for r in rows}
    for variable, lvls in gap_levels.items():
        for bv, lv in lvls:
            ids = reg.loc[(reg["boundary_version"] == bv) & (reg["level"] == lv), "region_id"]
            rows += [dict(region_id=rid, level=lv, boundary_version=bv, year=years[variable], layer="culture",
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in ids if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels, max_residual, info


def main() -> int:
    df, labels, max_residual, info = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; years", d.groupby("variable")["year"].unique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print("categories:", d.groupby("variable")["category"].nunique().to_dict())
    print("largest ethnicity residual 'not listed separately':", max_residual)
    print("largest |sum of items - published total| (citizenship / country of birth):", max_partition_diff[0])
    for tid, inf in info.items():
        print(tid, inf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
