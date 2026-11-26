"""Estonia 2021 Census (Statistics Estonia PxWeb JSON-stat extracts) -> common format.

Tables (age group = total, sex = total):
  RL21429 ethnic nationality                 -> culture/ethnicity
  RL21434 mother tongue                      -> language/mother_tongue
  RL21452 religion, persons aged 15 and over -> religion/religion
  (RL21422 citizenship and RL21423 country of birth are downloaded but no longer used: the newer population
  register tables of transform_stat_estonia_register.py cover every level they covered, QUESTIONS.md Q58.)

`category` = Estonian label as published (et extract, leading hierarchy dots removed); the English label of
the same code (en extract) goes to the .labels_en.json sidecar. The first item is the total. Religion: the
item "Feels an affiliation to a religion" is the sum of the denominations listed under it and is excluded
(its sub-items are used). Country of birth: "Foreign country" is the sum of the countries listed after it and
is excluded (those countries are used; the partition check against the total confirms it).

Geography (the place-of-residence dimension mixes levels; QUESTIONS.md Q10 = A + B):
  - "Whole country" (code 1)       -> NUTS0 EE and NUTS2 EE00 (same territory)
  - NUTS 3 rows (EE001...EE00A)    -> NUTS3, as published
  - the 79 municipalities          -> LAU2024 `EE_<EHAK>` (digits 5-8 of the 14-digit code); all 79 must
                                      match the GISCO LAU 2024 catalog
  - the 15 counties (00CC0000000000) -> county `EE_00CC` on the official boundaries (EHAK2017)
Sub-municipal units are not used. RL21423 (country of birth) is published by county only: only its county
rows are used (its country row would duplicate Eurostat's census country of birth at NUTS 0).

Checks: ethnicity, mother tongue and citizenship are counts in which the published municipal figures differ
by a few persons from the published totals (apparently statistical disclosure control; the country row adds
up exactly): every partition may differ from its total by at most MAX_MUNICIPAL_DIFF persons, the 79
municipal (and the 15 county) totals must add up exactly to the country total, and each category's municipal
(county) figures may differ from the country figure by at most MAX_MUNICIPAL_DIFF.
Religion figures are rounded to tens by Statistics Estonia ("due to rounding, the values of the aggregated
data may differ from the sum"): the partition may differ from the total by at most 5 per item.
In every table share = value / sum of the published items of the partition (sums to 1; same rule as the
Eurostat census tables); `value` keeps the published figures unchanged. Religion cells marked "." ("data too uncertain for
publication") are never filled: when a region has suppressed items but its total is published, the published
items are kept and the explicit residual "Not published (too uncertain)" = published total - sum of the published
items is added; then share = value / published total (QUESTIONS.md Q16 = B). A region whose total is suppressed
(or whose rounded published items exceed the total) gets 'no data'. All other NUTS2024 / LAU2024 / EHAK2017 regions of those levels get 'no data'
(country of birth: 'no data' at every level except county; ethnicity: 'no data' at country and county level,
where the newer register figures of transform_stat_estonia_register.py are used, QUESTIONS.md Q48).

Writes data/processed/estonia_stat_census2021.parquet and the .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "estonia/stat_census2021"
RAW = schema.RAW_DIR / "estonia" / "stat_census2021"
OUT = schema.PROCESSED_DIR / "estonia_stat_census2021.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "estonia_stat_census2021.labels_en.json"
YEAR = 2021
RESIDENCE = "Elukoht"
COUNTRY_CODE = "1"
COUNTRY_REGIONS = {"EE": ("NUTS0", "NUTS2024"), "EE00": ("NUTS2", "NUTS2024")}
NUTS3_RE = re.compile(r"EE00[0-9A-Z]")
MUNICIPALITY_RE = re.compile(r"00\d\d(\d{4})(?:000001|0000[LMV]4)")
COUNTY_RE = re.compile(r"(00\d\d)0000000000")
N_MUNICIPALITIES = 79
N_COUNTIES = 15
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU"),
              ("EHAK2017", "county")}
ALL_LEVELS = frozenset({"NUTS0", "NUTS2", "NUTS3", "LAU", "county"})
# table -> (layer, variable, English labels of items excluded from the partition, rounded figures, levels used)
TABLES = {
    # Ethnicity at country and county level comes from the newer population register (RV0222U,
    # transform_stat_estonia_register.py; QUESTIONS.md Q48): the census keeps NUTS 3 and the municipalities.
    "RL21429": ("culture", "ethnicity", set(), False, frozenset({"NUTS3", "LAU"})),
    "RL21434": ("language", "mother_tongue", set(), False, ALL_LEVELS),
    "RL21452": ("religion", "religion", {"Feels an affiliation to a religion"}, True, ALL_LEVELS),
    # RL21422 (citizenship) and RL21423 (country of birth) are no longer used: the population register tables
    # RV068 / RV069U (transform_stat_estonia_register.py, 1 Jan of the latest year) are published at every level
    # where these census tables were (QUESTIONS.md Q58). Their raw files are still downloaded for reference.
}
ROUNDING_PER_ITEM = 5
# The municipal figures of a category may differ by a few persons from the country figure as published
# (totals match exactly); larger differences mean a parsing error.
MAX_MUNICIPAL_DIFF = 10
max_diff: dict[str, int] = {}
max_partition_diff: dict[str, int] = {}
RESIDUAL = "__not_published__"
residuals: list[int] = []
negative_residuals: list[int] = []


def clean(s) -> str:
    """Collapse whitespace and drop the leading hierarchy dots of PxWeb labels."""
    return " ".join(str(s).split()).lstrip(".").strip()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def ordered(js: dict, dim: str) -> list[str]:
    idx = js["dimension"][dim]["category"]["index"]
    return sorted(idx, key=idx.get)


def category_dim(js: dict) -> str:
    dims = [d for d, n in zip(js["id"], js["size"]) if n > 1 and d != RESIDENCE]
    if len(dims) != 1:
        raise ValueError(f"expected one category dimension, got {dims}")
    return dims[0]


def cells(js: dict) -> dict[str, dict[str, int | None]]:
    """{residence code: {category code: value or None (suppressed)}}; every other dimension has 1 item."""
    ids, sizes = js["id"], js["size"]
    cat = category_dim(js)
    for d, n in zip(ids, sizes):
        if d not in (cat, RESIDENCE) and n != 1:
            raise ValueError(f"dimension {d} is not fixed to one item")
    strides, s = {}, 1
    for d, n in zip(reversed(ids), reversed(sizes)):
        strides[d] = s
        s *= n
    rpos = js["dimension"][RESIDENCE]["category"]["index"]
    cpos = js["dimension"][cat]["category"]["index"]
    return {r: {c: js["value"][rp * strides[RESIDENCE] + cp * strides[cat]] for c, cp in cpos.items()}
            for r, rp in rpos.items()}


def regions(residence: dict[str, str], lau: dict[str, str], recoded: dict | None = None,
            counties: set[str] | None = None,
            levels: frozenset = ALL_LEVELS) -> dict[str, tuple[str, str, str]]:
    """{residence code: (region_id, level, boundary_version)} for the NUTS3, county and municipality rows
    whose level is in `levels` (all 79 municipalities / 15 counties required when that level is used).

    `residence` = {code: Estonian label}, `lau` = {LAU id: national name}. A municipality is matched by
    its EHAK code and its Estonian name must equal the LAU name; when the EHAK code is not in LAU 2024
    (code revised since 2021), an exact name match is accepted and recorded in `recoded`."""
    by_name = {name: rid for rid, name in lau.items()}
    out = {}
    for code, label in residence.items():
        if code == COUNTRY_CODE:
            continue
        if NUTS3_RE.fullmatch(code):
            if "NUTS3" in levels:
                out[code] = (code, "NUTS3", "NUTS2024")
        elif m := COUNTY_RE.fullmatch(code):
            if "county" in levels:
                out[code] = (f"EE_{m.group(1)}", "county", "EHAK2017")
        elif (m := MUNICIPALITY_RE.fullmatch(code)) and "LAU" in levels:
            name, rid = clean(label), f"EE_{m.group(1)}"
            if rid not in lau:
                if name not in by_name:
                    raise ValueError(f"municipality {code} ({name}) not in the LAU 2024 catalog")
                if recoded is not None:
                    recoded[rid] = by_name[name]
                rid = by_name[name]
            if lau[rid] != name:
                raise ValueError(f"municipality {code}: name {name!r} != LAU {rid} {lau[rid]!r}")
            out[code] = (rid, "LAU", "LAU2024")
    munis = {rid for rid, lv, _ in out.values() if lv == "LAU"}
    lau_ids = set(lau)
    if "LAU" in levels and munis != lau_ids:
        raise ValueError(f"municipalities {len(munis)} != {len(lau_ids)} Estonian LAU 2024 units: "
                         f"{sorted(lau_ids ^ munis)[:5]}")
    found = {rid for rid, lv, _ in out.values() if lv == "county"}
    if "county" in levels and counties is not None and found != counties:
        raise ValueError(f"counties {sorted(found)} != EHAK2017 catalog {sorted(counties)}")
    return out


def partition(vals: dict, total_code: str, kept: list[str], rounded: bool) -> dict | None:
    """{code: share} for one region, or None when its total is suppressed (-> 'no data').

    With suppressed items (and a published total) the result also has the key RESIDUAL, whose value is
    the published total minus the sum of the published items (Q16 = B); shares are over the total."""
    if vals[total_code] is None:
        return None
    if any(vals[c] is None for c in kept):
        total = vals[total_code]
        published = {c: vals[c] for c in kept if vals[c] is not None}
        residual = total - sum(published.values())
        if residual < 0:
            # Rounding to tens can make the published items exceed the total; the gap is then not
            # measurable, so the region keeps 'no data' rather than a negative or invented residual.
            negative_residuals.append(residual)
            return None
        out = {c: v / total for c, v in published.items()}
        out[RESIDUAL] = residual / total
        residuals.append(residual)
        return out
    total, s = vals[total_code], sum(vals[c] for c in kept)
    limit = ROUNDING_PER_ITEM * len(kept) if rounded else MAX_MUNICIPAL_DIFF
    if abs(s - total) > limit:
        raise ValueError(f"partition {s} != total {total}")
    denom = s
    key = "religion" if rounded else "exact tables"
    max_partition_diff[key] = max(max_partition_diff.get(key, 0), abs(s - total))
    return {c: vals[c] / denom for c in kept} if denom else None


def read_table(tid: str, labels: dict, lau: dict[str, str], recoded: dict | None = None,
               counties: set[str] | None = None) -> tuple[list[dict], int]:
    """Rows of one table and the number of regions left as 'no data' because of suppressed cells."""
    layer, variable, excluded, rounded, levels = TABLES[tid]
    en, et = load(RAW / f"{tid}.en.json"), load(RAW / f"{tid}.et.json")
    cat_en, cat_et = category_dim(en), category_dim(et)
    if en["value"] != et["value"] or ordered(en, cat_en) != ordered(et, cat_et):
        raise ValueError(f"{tid}: en and et extracts differ")
    lab_en = en["dimension"][cat_en]["category"]["label"]
    lab_et = et["dimension"][cat_et]["category"]["label"]
    items = ordered(en, cat_en)
    total_code = items[0]
    if "total" not in lab_en[total_code].lower():
        raise ValueError(f"{tid}: first item is not the total: {lab_en[total_code]}")
    kept = [c for c in items[1:] if clean(lab_en[c]) not in excluded]
    if len(kept) != len(items) - 1 - len(excluded):
        raise ValueError(f"{tid}: excluded items not found: {excluded}")
    for c in kept:
        labels.setdefault(variable, {})[clean(lab_et[c])] = clean(lab_en[c])

    data = cells(et)
    targets = {}
    if "NUTS0" in levels:
        targets[COUNTRY_CODE] = list(COUNTRY_REGIONS.items())
    residence = et["dimension"][RESIDENCE]["category"]["label"]
    for code, (rid, lv, bv) in regions(residence, lau, recoded, counties, levels).items():
        targets[code] = [(rid, (lv, bv))]
    if not rounded:
        for unit in ("LAU", "county"):
            unit_codes = [c for c, t in targets.items() if t[0][1][0] == unit]
            if not unit_codes:
                continue
            for c in [total_code] + kept:
                diff = abs(sum(data[m][c] for m in unit_codes) - data[COUNTRY_CODE][c])
                if diff > (0 if c == total_code else MAX_MUNICIPAL_DIFF):
                    raise ValueError(f"{tid} {c}: {unit} figures differ from the country by {diff}")
                max_diff[tid] = max(max_diff.get(tid, 0), diff)

    rows, suppressed = [], 0
    for code, tgts in targets.items():
        shares = partition(data[code], total_code, kept, rounded)
        if shares is None:
            suppressed += 1
            continue
        for rid, (lv, bv) in tgts:
            rows += [dict(region_id=rid, level=lv, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=clean(lab_et[c]), value=data[code][c],
                          share=shares[c], source_id=SOURCE_ID)
                     for c in kept if data[code][c]]
            if shares.get(RESIDUAL):
                residual = data[code][total_code] - sum(data[code][c] for c in kept if data[code][c])
                rows.append(dict(region_id=rid, level=lv, boundary_version=bv, year=YEAR, layer=layer,
                                 variable=variable, category=schema.NOT_PUBLISHED_UNCERTAIN, value=residual,
                                 share=shares[RESIDUAL], source_id=SOURCE_ID))
                labels.setdefault(variable, {})[schema.NOT_PUBLISHED_UNCERTAIN] = schema.NOT_PUBLISHED_UNCERTAIN
    return rows, suppressed


def catalog() -> pd.DataFrame:
    return pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str,
                                  keep_default_na=False)
                      for v in ("NUTS2024", "LAU2024", "EHAK2017")])


def transform() -> tuple[pd.DataFrame, dict, dict, dict]:
    reg = catalog()
    ee = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("EE_")]
    lau = {rid: clean(name) for rid, name in zip(ee["region_id"], ee["name"])}
    if len(lau) != N_MUNICIPALITIES:
        raise ValueError(f"expected {N_MUNICIPALITIES} Estonian LAU, got {len(lau)}")
    counties = set(reg.loc[reg["boundary_version"] == "EHAK2017", "region_id"])
    if len(counties) != N_COUNTIES:
        raise ValueError(f"expected {N_COUNTIES} Estonian counties, got {len(counties)}")
    labels: dict = {}
    recoded: dict = {}
    rows, suppressed = [], {}
    for tid in TABLES:
        r, n = read_table(tid, labels, lau, recoded, counties)
        rows += r
        suppressed[TABLES[tid][1]] = n
    covered = {(r["layer"], r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable, _, _, _ in TABLES.values():
        for (bv, lv), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lv) not in GAP_LEVELS:
                continue
            gaps += [dict(region_id=rid, level=lv, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in g["region_id"] if (layer, variable, rid) not in covered]
    df = schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))
    return df, labels, suppressed, recoded


def main() -> int:
    df, labels, suppressed, recoded = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    print("regions 'no data' because of a suppressed total or a negative residual:", suppressed)
    print(f"residual '{schema.NOT_PUBLISHED_UNCERTAIN}' added in {len(residuals)} regions "
          f"(min {min(residuals, default=0)}, max {max(residuals, default=0)}); "
          f"negative residuals left as 'no data': {negative_residuals}")
    print("EHAK codes matched by name (code revised since 2021):", recoded)
    print("max |sum of municipalities - country| per category:", max_diff)
    print("max |partition - published total|:", max_partition_diff)
    return 0


if __name__ == "__main__":
    sys.exit(main())
