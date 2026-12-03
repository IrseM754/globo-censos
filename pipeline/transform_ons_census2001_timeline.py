r"""England and Wales, 2001 Census (ONS via Nomis; download_ons_census2001_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/uk/ons_census2001_timeline/*
Writes  data/processed/uk_ons_census2001_timeline.csv and the .labels_en.json sidecar (--out-dir to change)

The 2001 counterparts of the 2011 modes of transform_nomis_ew_timeline.py (same layers and variables):
  KS006 Ethnic group      -> culture/ethnicity        (16 groups: the 5 published sub-totals left out)
  KS007 Religion          -> religion/religion        (9, incl. "Religion not stated")
  UV008 Country of birth  -> culture/country_of_birth (most detailed cells of the Nomis category tree)
The 2001 census of England and Wales asked no main-language or passport question: no 2001 counterpart of those modes.
Categories as published (English; runs of spaces collapsed, e.g. "Other  South and Eastern Africa"). The detailed
categories are the leaves of the Nomis codelist (codes that are no other code's `parentcode`, after PARENT_FIX),
total (code 0) excluded. The 2001 figures are randomly adjusted (small cell adjustment), each area on its own: in every area the
leaves add up exactly to that area's published total (checked), share = value / total; but the districts of a
region add up to the published region figure only approximately (England and Wales: within 61 persons per
category, checked against MAX_ABS_DIFF / MAX_REL_DIFF), and a district's table total can differ by a few persons
from its KS001 total. The region rows are therefore the published ones, and a merged authority's figures are the
sums of the published district cells (its total = the sum of the district totals).

Nation level (QUESTIONS.md Q122, uk_nation.py): England = the published E92000001 row of the Nomis "countries"
geography (TYPE499, never the sum of regions or districts); Wales = the TLL rows re-coded (the published W92000004 row,
checked equal in both files); Scotland and Northern Ireland -> 'no data'.

Geography. The figures are taken for the 376 districts / unitary authorities of the 2001 census (Nomis TYPE486,
GSS codes) and a today's local authority (UKLAD2023) gets data only when it is a whole 2001 district or an exact
union of whole 2001 districts; its figures are then the sums of the published district figures (never split,
never re-estimated). The chain 2001 district -> local authority 2011 -> 2021 -> 2023 is built from official
lists:
  1. 2001 -> 2009/2011 unitaries: the districts Nomis files under each TYPE464 authority (prior to April 2015) whose
     code is not a 2001 code (Cornwall, Wiltshire, Shropshire, County Durham, Northumberland, Cheshire East, Cheshire
     West and Chester, Central Bedfordshire...); the KS001 total of every TYPE464 authority equals the sum of its
     districts and every 2001 district is filed exactly once (checked). Codes shared by TYPE486 and TYPE464 have
     identical KS001 totals (checked).
  2. 2011 -> 2021: ONS lookup LAD11_LAD21_EW_LU; 2022 -> 2023: ONS lookup LAD22_LAD23_UK_LU (no changes in 2022).
GSS codes change when an area's boundary or its entity type changes. A one-to-one code change within the same
entity type (same first three characters, e.g. E08000020 -> E08000037 Gateshead, E07000100 -> E07000240 St Albans)
is a boundary change: the today's authority gets 'no data' (Gateshead, Northumberland, East Hertfordshire,
Stevenage, St Albans, Welwyn Hatfield). A one-to-one change of entity type (district E07 -> unitary E06: Bedford
2009, Isles of Scilly 2009) is a change of status only and keeps the data (KS001 totals equal). Many-to-one changes
are mergers of whole districts: summed (BCP, Dorset, Buckinghamshire, East and West Suffolk, Somerset West and
Taunton -> Somerset, North and West Northamptonshire, Cumberland, Westmorland and Furness, North Yorkshire, and the
2009 unitaries) unless one of the parts itself changed boundary. The 9 English regions and Wales -> ITL1 (published
region rows; checked against the district sums). Scotland and Northern Ireland are not in this source -> 'no data'.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/ons_census2001_timeline"
RAW = schema.RAW_DIR / "uk" / "ons_census2001_timeline"
NAME = "uk_ons_census2001_timeline"
YEAR = 2001
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
REGION_ITL1 = {f"E1200000{i}": f"TL{c}" for i, c in zip(range(1, 10), "CDEFGHIJK")} | {"W92000004": "TLL"}
N_DISTRICTS_2001 = 376
# England and Wales sum of the districts vs sum of the regions, per category (small cell adjustment of each area)
MAX_ABS_DIFF, MAX_REL_DIFF = 100, 0.001
# table -> (layer, variable, Nomis dimension)
# Nomis codelist of UV008 files three cells one level too high: "EU countries" and "Non EU countries in Western
# Europe" are the parts of "Other Western Europe" (not of "Europe"), and "Other Central and Western Africa" is a part
# of "Central and Western Africa" (not of "Africa"): with the published parentcode those aggregates would have no
# children and the leaves would not add up. Corrected here; every node of the tree is checked to be the exact sum of
# its children in every area.
PARENT_FIX = {"C_COB": {11: 10, 25: 10, 42: 38}}
TABLES = {"KS006": ("culture", "ethnicity", "C_ETHPUK11"),
          "KS007": ("religion", "religion", "C_RELPUK11"),
          "UV008": ("culture", "country_of_birth", "C_COB")}


def have_raw() -> bool:
    return all((RAW / f"{t}_{g}.csv").is_file() for t in TABLES for g in ("TYPE486", "TYPE480", "TYPE499"))


def clean(s: str) -> str:
    return " ".join(str(s).split())


def category_tree(dim: str) -> tuple[dict[int, str], dict[int, list[int]]]:
    """({leaf code: label} without the total, in codelist order; {parent code: child codes}) of a Nomis codelist,
    with PARENT_FIX applied."""
    d = json.loads((RAW / f"codelist_{dim.lower()}.json").read_text(encoding="utf-8"))
    codes = d["structure"]["codelists"]["codelist"][0]["code"]
    parent = {int(c["value"]): c.get("parentcode") for c in codes} | PARENT_FIX.get(dim, {})
    children: dict[int, list[int]] = defaultdict(list)
    for c, p in parent.items():
        if p is not None:
            children[int(p)].append(c)
    out = {int(c["value"]): clean(c["description"]["value"]) for c in codes
           if int(c["value"]) not in children and int(c["value"]) != 0}
    if len(set(out.values())) != len(out):
        raise ValueError(f"{dim}: repeated leaf labels")
    return out, dict(children)


def read_table(table: str, geo: str, dim: str) -> dict[str, dict[int, int]]:
    """{area code: {category code: value}} of a Nomis CSV."""
    df = pd.read_csv(RAW / f"{table}_{geo}.csv", dtype={"OBS_VALUE": "Int64"})
    if (df["MEASURES"] != 20100).any() or df["OBS_VALUE"].isna().any() or (df["DATE"] != YEAR).any():
        raise ValueError(f"{table} {geo}: unexpected measure, date or empty value")
    out: dict[str, dict[int, int]] = defaultdict(dict)
    for code, cat, v in zip(df["GEOGRAPHY_CODE"], df[dim], df["OBS_VALUE"]):
        out[code][int(cat)] = int(v)
    return dict(out)


def ks001(path: Path) -> dict[str, int]:
    df = pd.read_csv(path)
    if (df["CELL_NAME"] != "All people").any() or df["GEOGRAPHY_CODE"].duplicated().any():
        raise ValueError(f"{path.name}: unexpected cells or repeated areas")
    return dict(zip(df["GEOGRAPHY_CODE"], df["OBS_VALUE"].astype(int)))


def lookup(name: str, src: str, dst: str) -> dict[str, str]:
    d = json.loads((RAW / name).read_text(encoding="utf-8"))
    out = {}
    for f in d["features"]:
        a = f["attributes"]
        if out.setdefault(a[src], a[dst]) != a[dst]:
            raise ValueError(f"{name}: {a[src]} maps to several codes")
    return out


def recode_kind(old: str, new: str, n_sources: int) -> str:
    """'same', 'merge', 'status' (one-to-one, entity type changed) or 'boundary' (one-to-one, same entity type)."""
    if n_sources > 1:
        return "merge"
    if old == new:
        return "same"
    return "status" if old[:3] != new[:3] else "boundary"


def district_targets(lad23_ids: set[str]) -> tuple[dict[str, str], set[str], list[str]]:
    """({2001 district: UKLAD2023 code}, {UKLAD2023 codes with a boundary change on the way}, notes)."""
    districts = ks001(RAW / "KS001_TYPE486.csv")
    la464 = ks001(RAW / "KS001_TYPE464.csv")
    if len(districts) != N_DISTRICTS_2001:
        raise ValueError(f"{len(districts)} 2001 districts, expected {N_DISTRICTS_2001}")
    children: dict[str, list[str]] = {}
    for code, total in la464.items():
        if code in districts:
            if districts[code] != total:
                raise ValueError(f"{code}: KS001 total differs between TYPE486 and TYPE464")
            children[code] = [code]
            continue
        kids = ks001(RAW / f"KS001_children_{code}.csv")
        if sum(kids.values()) != total or not set(kids) <= set(districts):
            raise ValueError(f"{code}: districts {sorted(kids)} do not add up to the TYPE464 total")
        children[code] = sorted(kids)
    filed = [d for k in children.values() for d in k]
    if sorted(filed) != sorted(districts):
        raise ValueError("2001 districts not filed exactly once under the TYPE464 authorities")

    l11 = lookup("LAD11_LAD21_EW_LU.json", "LAD11CD", "LAD21CD")
    l22 = lookup("LAD22_LAD23_UK_LU.json", "LAD22CD", "LAD23CD")
    n11, n22 = defaultdict(int), defaultdict(int)
    for v in l11.values():
        n11[v] += 1
    for v in l22.values():
        n22[v] += 1
    changed: set[str] = set()
    target: dict[str, str] = {}
    notes = []
    for p, kids in children.items():
        flags = [recode_kind(k, p, len(kids)) for k in kids]
        if p in l11:
            lad21 = l11[p]
            flags.append(recode_kind(p, lad21, n11[lad21]))
        elif p in set(l11.values()):  # Nomis already filed the 2001 districts under a later (2013-2018) code
            lad21 = p
            flags.append(recode_kind(next(k for k, v in l11.items() if v == p), p, n11[p]))
        else:
            raise ValueError(f"{p}: not in the LAD11 -> LAD21 lookup")
        if lad21 not in l22:
            raise ValueError(f"{lad21}: not in the LAD22 -> LAD23 lookup")
        lad23 = l22[lad21]
        flags.append(recode_kind(lad21, lad23, n22[lad23]))
        if lad23 not in lad23_ids:
            raise ValueError(f"{lad23}: not in {LAD_VERSION}")
        for k in kids:
            target[k] = lad23
        if "boundary" in flags:
            changed.add(lad23)
        if set(flags) - {"same"}:
            notes.append(f"{'+'.join(kids)} -> {p} -> {lad21} -> {lad23}: {','.join(flags)}")
    return target, changed, notes


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    cat_lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    target, changed, notes = district_targets(set(cat_lad["region_id"]))
    for n in notes:
        print("  ", n)
    rows: list[dict] = []
    england: list[dict] = []
    labels: dict[str, dict[str, str]] = {}
    for table, (layer, variable, dim) in TABLES.items():
        leaves, children = category_tree(dim)
        dist, reg = read_table(table, "TYPE486", dim), read_table(table, "TYPE480", dim)
        if set(dist) != set(target) or set(reg) != set(REGION_ITL1):
            raise ValueError(f"{table}: unexpected area codes")
        for code, cells in {**dist, **reg}.items():
            if set(leaves) - set(cells) or sum(cells[c] for c in leaves) != cells[0] or cells[0] <= 0:
                raise ValueError(f"{table} {code}: leaves do not add up to the total {cells.get(0)}")
            for p, kids in children.items():
                if sum(cells[k] for k in kids) != cells[p]:
                    raise ValueError(f"{table} {code}: children of category {p} do not add up to it")
        ctry = read_table(table, "TYPE499", dim)
        eng = ctry.get(uk_nation.ENGLAND)
        if eng is None or ctry.get(uk_nation.WALES) != reg["W92000004"] or sum(eng[c] for c in leaves) != eng[0]:
            raise ValueError(f"{table}: England missing, leaves not adding up, or Wales differs between files")
        england += uk_nation.england_rows(eng[0], {leaves[c]: eng[c] for c in leaves}, layer, variable, YEAR,
                                          SOURCE_ID)
        for cat in reg["W92000004"]:  # each area is adjusted on its own: sums agree only approximately
            ew_dist, ew_reg = sum(v[cat] for v in dist.values()), sum(v[cat] for v in reg.values())
            if abs(ew_dist - ew_reg) > max(MAX_ABS_DIFF, MAX_REL_DIFF * ew_reg):
                raise ValueError(f"{table} category {cat}: districts {ew_dist} and regions {ew_reg} differ")
        sums: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        for d, cells in dist.items():
            if target[d] not in changed:
                for c in [0, *leaves]:
                    sums[target[d]][c] += cells[c]
        units = [(c, LAD_LEVEL, LAD_VERSION, sums[c]) for c in sorted(sums)] + \
                [(REGION_ITL1[c], ITL_LEVEL, ITL_VERSION, reg[c]) for c in sorted(reg)]
        for rid, lvl, bv, cells in units:
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=leaves[c], value=cells[c], share=cells[c] / cells[0],
                          source_id=SOURCE_ID) for c in leaves if cells[c]]
        covered = {u[0] for u in units}
        for bv, lvl, ids in ((LAD_VERSION, LAD_LEVEL, cat_lad["region_id"]),
                             (ITL_VERSION, ITL_LEVEL, cat_itl["region_id"])):
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in ids if rid not in covered]
        labels[variable] = {v: v for v in leaves.values()}  # published in English
        print(f"{table} ({variable}): England and Wales {sum(v[0] for v in reg.values())}, {len(leaves)} categories,"
              f" {len(sums)} local authorities with data, {len(set(target.values()) - set(sums))} with a boundary change")
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    nation = uk_nation.nation_rows(df, pd.DataFrame(england, columns=schema.COLUMNS))
    return pd.concat([df, nation], ignore_index=True), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    if not have_raw():
        print(f"Missing files in {RAW}; run pipeline/download_ons_census2001_timeline.py first")
        return 1
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out, lab = args.out_dir / f"{NAME}.csv", args.out_dir / f"{NAME}.labels_en.json"
    df.to_csv(out, index=False)
    lab.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {out} ({len(df)} rows)")
    print(f"Saved: {lab}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
