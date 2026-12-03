r"""Latvia, year-2000 figures published by CSP besides the census ethnicity table of latvija/csp_census_timeline
(download_csp_latvia_y2000_timeline.py) -> common format: what Latvia shows at the first position of the timeline
(QUESTIONS.md Q125).

Reads   data/raw/latvija/csp_y2000_timeline/*.json
Writes  <out-dir>/latvija_csp_y2000_timeline.parquet (parquet: the LAU "no data" rows of all Europe make a huge
        CSV) and the .labels_en.json sidecar

  IRV010     citizenship, whole country             -> culture/citizenship        NUTS0 LV, NUTS2 LV00
  IRV050     country of birth, whole country        -> culture/country_of_birth   NUTS0 LV, NUTS2 LV00
  TSK00-106  mother tongue (2000 census)            -> language/mother_tongue     NUTS0, NUTS2, 7 state cities (LAU)
  RIG040     ethnicity (experimental statistics)    -> culture/ethnicity          NUTS3, LAU except the 7 state cities
  RIG030     citizenship (experimental statistics)  -> culture/citizenship        NUTS3, LAU; only with
                                                                                  --experimental all
Year 2000: the reference of every table is read from the files, never assumed: the time period must be "2000" and
its note must be "Population and Housing Census data on 31.03.2000." (TSK00-106 has no time dimension: it is a table
of the portal's folder "Population and Housing Census 2000").

`category` = Latvian label as published (leading hierarchy dots removed); English label of the same code in the
sidecar. Nothing is estimated and no published figure is added up into a new one:
  - IRV010: total = citizens of Latvia + non-citizens of Latvia + stateless + foreigners; foreigners = citizens of
    EU-27 countries + other citizenship (not EU-27); each group = the countries listed under it (+ "Other
    citizenship"). All three levels are checked; the partition written is the finest one (statuses and countries),
    the group subtotals are left out. Countries published as "…" in 2000 are, as the table's note says, included in
    "Other citizenship": they are skipped and the partition must still add up exactly.
  - IRV050: total = Latvia + born abroad; born abroad = EU-27 + other countries; each group = its countries
    (+ "Other countries" and "Unknown"); same rule.
  - TSK00-106: total = Latvian + Russian + other mother tongue (the "know ..." items are language skills, not read).
  - RIG030 / RIG040 are labelled "experimental statistics" by CSP: the 2000 census population placed by address
    coordinates in the boundaries of 1 January 2026. They are used only for the statistical regions and the
    municipalities, where nothing else is published for 2000, and never for the whole country (their national total
    and their split by citizenship differ from IRV010's). RIG030: total = the four items. RIG040: total = six
    ethnicities + "other ethnicities excluding ..."; that item = the eleven smaller ethnicities + "other
    ethnicities, including not selected...": the fine partition is written where every item is published, the
    coarse one (seven items) where CSP suppresses the small ethnicities; a unit where neither is complete is left
    as 'no data'. The seven State cities already have the 2000 census ethnicity table (latvija/csp_census_timeline,
    TSK00-104): RIG040 is not written for them, so no region has two ethnicity figures for 2000.
    --experimental ethnicity (default) writes RIG040 only; `all` adds RIG030; `none` leaves both out. RIG030 is
    not written by default because its split of the 2000 census population is not the one of the official table:
    for the whole country RIG030 gives 503 974 non-citizens of Latvia and 83 848 persons of "other citizenship",
    IRV010 582 175 non-citizens and 8 337 foreigners other than Russian citizens plus stateless (the citizens of
    Latvia and of Russia agree to within 0.2 %); RIG040's national figures differ from the census table TSK00-104
    by a few hundred persons only. Whether to show RIG030 is asked in QUESTIONS.md.

Geography: Latvia -> NUTS0 LV and NUTS2 LV00 (same territory); statistical regions valid from 2024 = NUTS 2024
NUTS 3 codes; State cities and municipalities -> LAU 2024 `LV_<code>` (names checked against the catalog, as in
transform_csp_latvia.regions). TSK00-106: only the seven cities under state jurisdiction whose territory is today's
State city (as in transform_csp_latvia_census_timeline); the 2000 districts no longer exist. Units created after
LAU 2024 (Madona from 01.07.2025), towns, neighbourhoods, densely populated areas and "unknown" rows are not used.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
import transform_csp_latvia as reg_base  # noqa: E402
import transform_csp_latvia_census_timeline as census  # noqa: E402

SOURCE_ID = "latvija/csp_y2000_timeline"
STEM = "latvija_csp_y2000_timeline"
RAW = schema.RAW_DIR / "latvija" / "csp_y2000_timeline"
YEAR = 2000
YEAR_NOTE = "Population and Housing Census data on 31.03.2000."
COUNTRY = [("LV", "NUTS0", "NUTS2024"), ("LV00", "NUTS2", "NUTS2024")]
TOTAL = "TOTAL"
# national tables: (layer, variable, category dimension, {subtotal code: [its direct children]}); a child that is
# itself a key is a subtotal; "*" + code = every item listed after that code up to the next subtotal code
NATIONAL = {
    "IRV010": ("culture", "citizenship", "CITIZEN",
               {TOTAL: ["CITIZ_LV", "NCITIZ_LV", "REF_UA", "STLS", "FOR"],
                "FOR": ["CITIZ_EU27_2020_X_LV", "CITIZ_X_EU27_2020"],
                "CITIZ_EU27_2020_X_LV": "*", "CITIZ_X_EU27_2020": "*"}),
    "IRV050": ("culture", "country_of_birth", "COUNTRY_BIRTH",
               {TOTAL: ["LV", "BORN_ABROAD"], "BORN_ABROAD": ["EU27_2020_X_LV", "NEU27_2020"],
                "EU27_2020_X_LV": "*", "NEU27_2020": "*"}),
}
MOTHER_TONGUE = ("TSK00-106", "Pilsēta, rajons", "Valodu prasme", ["1", "2", "3"])
MOTHER_TONGUE_EN = ["Latvian as mother tongue", "Russian as mother tongue", "Other mother tongue"]
RIG_CITIZEN = ["CITIZ_LV", "NCITIZ_LV", "CITIZ_RU", "CITIZ_OTH"]
RIG_ETH_MAIN = ["E_LAT", "E_RUS", "E_BRU", "E_UKR", "E_POL", "E_LIT"]
RIG_ETH_OTHER = "OTH_NSP_UNK_1"       # "Other ethnicities excluding Latvians, Russians, ..." = the items after it
EXPERIMENTAL = {   # table: (layer, variable, category dimension)
    "RIG030": ("culture", "citizenship", "CITIZEN"),
    "RIG040": ("culture", "ethnicity", "ETHNICITY"),
}
AREA = "AllAreaLV"

clean = reg_base.clean
load = reg_base.load
ordered = reg_base.ordered


def have_raw() -> bool:
    names = [*NATIONAL, MOTHER_TONGUE[0], *EXPERIMENTAL]
    return all((RAW / f"{t}.{lang}.json").is_file() for t in names for lang in ("en", "lv"))


def pair(tid: str, cat: str) -> tuple[dict, dict]:
    en, lv = load(RAW / f"{tid}.en.json"), load(RAW / f"{tid}.lv.json")
    if en["value"] != lv["value"] or ordered(en, cat) != ordered(lv, cat):
        raise ValueError(f"{tid}: en and lv extracts differ")
    return en, lv


def check_year(tid: str, en: dict) -> None:
    time = en["dimension"]["TIME"]
    if ordered(en, "TIME") != [str(YEAR)] or YEAR_NOTE not in (time.get("note") or []):
        raise ValueError(f"{tid}: time period {ordered(en, 'TIME')}, note {time.get('note')}")


def table(js: dict, row: str, col: str) -> dict[str, dict[str, int | None]]:
    """{row code: {column code: value}}; every other dimension must have one item."""
    ids, sizes = js["id"], js["size"]
    strides, s = {}, 1
    for d, n in zip(reversed(ids), reversed(sizes)):
        if d not in (row, col) and n != 1:
            raise ValueError(f"dimension {d} is not fixed to one item")
        strides[d] = s
        s *= n
    r, c = js["dimension"][row]["category"]["index"], js["dimension"][col]["category"]["index"]
    return {rk: {ck: js["value"][rp * strides[row] + cp * strides[col]] for ck, cp in c.items()}
            for rk, rp in r.items()}


def national(parts: tl.Partitions, labels: dict) -> None:
    for tid, (layer, variable, cat, tree) in NATIONAL.items():
        en, lv = pair(tid, cat)
        check_year(tid, en)
        items = ordered(lv, cat)
        idx = lv["dimension"][cat]["category"]["index"]
        if lv["size"] != [1, len(items), 1]:
            raise ValueError(f"{tid}: unexpected shape {lv['size']}")
        val = {c: lv["value"][idx[c]] for c in items}
        children: dict[str, list[str]] = {}
        for parent, kids in tree.items():
            if kids == "*":     # the items listed after the subtotal, up to the next subtotal
                start = items.index(parent) + 1
                kids = []
                for c in items[start:]:
                    if c in tree:
                        break
                    kids.append(c)
            children[parent] = kids
        if set(items) != set(tree) | {k for kids in children.values() for k in kids}:
            raise ValueError(f"{tid}: items outside the published hierarchy")
        for parent, kids in children.items():
            if val[parent] is None or sum(val[k] or 0 for k in kids) != val[parent]:
                raise ValueError(f"{tid}: {parent} = {val[parent]} but its items add up to "
                                 f"{sum(val[k] or 0 for k in kids)}")
        leaves = [c for c in items if c not in tree and val[c]]
        lab_en, lab_lv = en["dimension"][cat]["category"]["label"], lv["dimension"][cat]["category"]["label"]
        values = {clean(lab_lv[c]): val[c] for c in leaves}
        if len(values) != len(leaves):
            raise ValueError(f"{tid}: a label twice")
        labels.setdefault(variable, {}).update({clean(lab_lv[c]): clean(lab_en[c]) for c in leaves})
        for rid, level, bv in COUNTRY:
            parts.add(rid, level, bv, YEAR, layer, variable, val[TOTAL], values, where=tid)


def mother_tongue(parts: tl.Partitions, labels: dict, lau: dict[str, str]) -> None:
    tid, area, cat, codes = MOTHER_TONGUE
    en, lv = pair(tid, cat)
    lab_en, lab_lv = en["dimension"][cat]["category"]["label"], lv["dimension"][cat]["category"]["label"]
    if [clean(lab_en[c]) for c in codes] != MOTHER_TONGUE_EN or ordered(lv, cat)[0] != "0":
        raise ValueError(f"{tid}: unexpected items {lab_en}")
    for rid, name in census.LAU_NAMES.items():
        if lau.get(rid) != name:
            raise ValueError(f"{rid}: LAU name {lau.get(rid)!r} != {name!r}")
    data = table(lv, area, cat)
    labels.setdefault("mother_tongue", {}).update({clean(lab_lv[c]): clean(lab_en[c]) for c in codes})
    for code, tgts in census.targets(en, area).items():
        values = {clean(lab_lv[c]): data[code][c] for c in codes}
        for rid, level, bv in tgts:
            parts.add(rid, level, bv, YEAR, "language", "mother_tongue", data[code]["0"], values,
                      where=f"{tid} {code}")


def experimental(parts: tl.Partitions, labels: dict, nuts3: set[str], lau: dict[str, str],
                 tables: list[str]) -> dict:
    report = {}
    cities = set(census.LAU_NAMES)
    for tid in tables:
        layer, variable, cat = EXPERIMENTAL[tid]
        en, lv = pair(tid, cat)
        check_year(tid, en)
        if "experimental statistics" not in load(RAW / f"{tid}.meta.en.json")["title"]:
            raise ValueError(f"{tid}: not the experimental table")
        items = ordered(lv, cat)
        if items[0] != TOTAL:
            raise ValueError(f"{tid}: first item {items[0]}")
        if tid == "RIG030":
            if items[1:] != RIG_CITIZEN:
                raise ValueError(f"{tid}: items {items}")
            partitions = [RIG_CITIZEN]
        else:
            fine = items[items.index(RIG_ETH_OTHER) + 1:]
            if items[1:items.index(RIG_ETH_OTHER)] != RIG_ETH_MAIN or not fine:
                raise ValueError(f"{tid}: items {items}")
            partitions = [RIG_ETH_MAIN + fine, RIG_ETH_MAIN + [RIG_ETH_OTHER]]
        lab_en, lab_lv = en["dimension"][cat]["category"]["label"], lv["dimension"][cat]["category"]["label"]
        data = table(lv, AREA, cat)
        areas = {c: lab for c, lab in lv["dimension"][AREA]["category"]["label"].items()}
        used = {"fine": 0, "coarse": 0, "skipped": []}
        for code, (rid, level, bv) in reg_base.regions(areas, nuts3, lau).items():
            if tid == "RIG040" and rid in cities:
                continue
            vals = data[code]
            part = reg_base.choose_partition(vals, partitions)
            if part is None:
                used["skipped"].append(code)
                continue
            if tid == "RIG040":     # the group and its items must agree wherever both are published
                if all(vals[c] is not None for c in partitions[0]) and \
                        sum(vals[c] for c in fine) != vals[RIG_ETH_OTHER]:
                    raise ValueError(f"{tid} {code}: small ethnicities do not add up to their group")
            used["fine" if part is partitions[0] else "coarse"] += 1
            labels.setdefault(variable, {}).update({clean(lab_lv[c]): clean(lab_en[c]) for c in part if vals[c]})
            parts.add(rid, level, bv, YEAR, layer, variable, vals[TOTAL], {clean(lab_lv[c]): vals[c] for c in part},
                      where=f"{tid} {code}")
        report[tid] = used
    return report


EXPERIMENTAL_CHOICES = {"none": [], "ethnicity": ["RIG040"], "all": ["RIG040", "RIG030"]}


def transform(experimental_tables: str = "ethnicity") -> tuple[pd.DataFrame, dict, dict]:
    reg = pd.concat([tl.regions(v) for v in ("NUTS2024", "LAU2024")])
    nuts3 = set(reg.loc[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("LV"), "region_id"])
    lv_lau = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("LV_")]
    lau = {rid: clean(n) for rid, n in zip(lv_lau["region_id"], lv_lau["name"])}
    parts = tl.Partitions(SOURCE_ID)
    labels: dict[str, dict[str, str]] = {}
    national(parts, labels)
    mother_tongue(parts, labels, lau)
    report = experimental(parts, labels, nuts3, lau, EXPERIMENTAL_CHOICES[experimental_tables])
    return parts.frame(), labels, report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--experimental", choices=sorted(EXPERIMENTAL_CHOICES), default="ethnicity",
                    help="experimental tables to write: RIG040 (ethnicity), RIG040 + RIG030 (all) or none")
    args = ap.parse_args(argv)
    df, labels, report = transform(args.experimental)
    tl.write(df, labels, STEM, out_dir=args.out_dir, parquet=True)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(d.groupby(["variable", "level"])["region_id"].nunique().to_string())
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
