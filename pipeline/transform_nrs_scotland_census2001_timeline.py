"""Scotland's Census 2001 (GROS / National Records of Scotland) by council area -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/uk/nrs_census2001_timeline/uv*.csv   (download_nrs_scotland_census2001_timeline.py)
Writes  data/processed/uk_nrs_census2001_timeline.csv and the .labels_en.json sidecar (--out-dir to change)

The 2001 counterparts of the 2011 modes of transform_nrs_scotland_census2011_timeline.py (same layers/variables):
  UV10 Ethnic group (Scotland)     -> culture/ethnicity        (14 groups, no sub-totals in this table)
  UV16 Current religion (Scotland) -> religion/religion        (11, Church of Scotland / Roman Catholic / Other
                                                                Christian separately, as in 2011 KS209SCb)
  UV08 Country of birth            -> culture/country_of_birth (most detailed cells: the aggregates of TREE_UV08
                                                                are left out)
Scotland's 2001 census asked about Gaelic ability only (no language used at home, no main language) and not about
passports: no 2001 counterpart of those modes. Categories as published (English; runs of spaces collapsed, e.g.
"Western and Central Asia (Asian countries in former USSR)"). The UV08 header is flat, so its category tree is
written out in TREE_UV08 (from the labels and the nesting of the 2001 UV08 table) and checked: every aggregate is
the exact sum of its parts in every row, the leaves add up exactly to "ALL PEOPLE" in every row and the council
areas add up exactly to Scotland in every column (all checked; otherwise the transform stops). Zeros ("-") not
written; share = value / total.

Geography. The files name the 32 council areas of 2001 (no codes); names are matched to the UKLAD2023 catalogue
(NAME_ALIASES for the spellings that differ). GSS council-area codes were issued in alphabetical order of the 32
council areas created in 1996 (S12000001 Aberdeen City ... S12000032 West Lothian) and a new code is issued only
when a boundary changes. A council area whose UKLAD2023 code is still in that original series (S12000001-S12000032)
has therefore not changed boundary since the series was issued: 18 council areas keep their 2001 figures. The other
14 have later codes (S12000033-S12000050: Aberdeen City, Aberdeenshire, Angus, Argyll and Bute, Dundee City, East
Dunbartonshire, City of Edinburgh, Glasgow City, North Lanarkshire, Renfrewshire, West Dunbartonshire, West Lothian
recoded before 2011; Fife and Perth and Kinross in 2018-2019): their 2001 figures do not refer to today's areas ->
'no data' (never re-estimated). Scotland -> UKITL2021 / ITL1 TLM. Every other UK local authority and ITL1 region ->
'no data' in this source.

Nation level (QUESTIONS.md Q122, uk_nation.py): the Scotland (TLM) ITL1 rows, already the published whole-nation
figures, re-coded to the ONS country code (UKCTRY2023 / nation); the other nations -> 'no data'.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/nrs_census2001_timeline"
RAW = schema.RAW_DIR / "uk" / "nrs_census2001_timeline"
NAME = "uk_nrs_census2001_timeline"
YEAR = 2001
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
SCOTLAND_NAME, SCOTLAND_ITL1 = "SCOTLAND", "TLM"
N_COUNCIL_AREAS = 32
LAST_ORIGINAL_CODE = 32  # S12000001-S12000032: the 1996 council areas in alphabetical order
TOTAL = "ALL PEOPLE"
NAME_ALIASES = {"Edinburgh, City of": "City of Edinburgh", "Eilean Siar": "Na h-Eileanan Siar"}
TREE_UV08 = {
    TOTAL: ["Europe", "Africa", "Asia", "North America", "South America", "Oceania", "Other"],
    "Europe": ["United Kingdom", "Republic of Ireland", "Ireland part not specified",
               "Channel Islands and Isle of Man", "Other Western Europe", "Eastern Europe"],
    "United Kingdom": ["England", "Scotland", "Northern Ireland", "Wales", "UK part not specified"],
    "Other Western Europe": ["EU Countries", "Non EU Countries in Western Europe"],
    "EU Countries": ["Austria", "Belgium", "Denmark", "Finland", "France", "Germany", "Greece", "Italy", "Luxembourg",
                     "Netherlands", "Portugal", "Spain", "Sweden"],
    "Eastern Europe": ["Albania", "Czech Republic", "Romania", "Poland", "Turkey", "Former Yugoslavia",
                       "Baltic States", "Other European countries in former USSR", "Other Eastern Europe"],
    "Africa": ["North Africa", "Central and Western Africa", "South and Eastern Africa"],
    "Central and Western Africa": ["Democratic Republic of Congo", "Nigeria", "Sierra Leone",
                                   "Other Central and Western Africa"],
    "South and Eastern Africa": ["Kenya", "Somalia", "South Africa", "Zimbabwe", "Other South and Eastern Africa"],
    "Asia": ["Middle East", "Far East", "Western and Central Asia (Asian countries in former USSR)", "South Asia"],
    "Middle East": ["Cyprus", "Iran", "Iraq", "Other Middle East"],
    "Far East": ["China", "Hong Kong", "Japan", "Malaysia", "Singapore", "Other Far East"],
    "South Asia": ["Afghanistan", "Bangladesh", "India", "Pakistan", "Sri Lanka", "Other South Asia"],
    "North America": ["Canada", "United States of America", "Jamaica", "Other Caribbean & West Indies",
                      "Other North America"],
    "Oceania": ["Australia", "New Zealand", "Other Oceania"],
}
# file -> (layer, variable, category tree or None = every column after the total is a category)
TABLES = {
    "uv10.csv": ("culture", "ethnicity", None),
    "uv16.csv": ("religion", "religion", None),
    "uv08.csv": ("culture", "country_of_birth", TREE_UV08),
}


def have_raw() -> bool:
    return all((RAW / f).is_file() for f in TABLES)


def clean(s: str) -> str:
    return " ".join(s.split())


def number(s: str) -> int:
    s = s.strip().replace(",", "")
    return 0 if s == "-" else int(s)


def read(path: Path) -> tuple[list[str], dict[str, list[int]]]:
    """(category labels, {area name: cells}) of a 2001 council-area CSV; first label = the total."""
    with path.open(encoding="latin-1", newline="") as f:
        lines = [r for r in csv.reader(f) if len(r) > 2]
    header = [clean(c) for c in lines[0][1:]]
    if lines[0][0].strip() or header[0] != TOTAL:
        raise ValueError(f"{path.name}: unexpected header {lines[0][:3]}")
    rows = {}
    for r in lines[1:]:
        cells = [number(c) for c in r[1:len(header) + 1]]
        name = clean(r[0])
        if len(cells) != len(header) or any(c.strip() for c in r[len(header) + 1:]) or name in rows:
            raise ValueError(f"{path.name} {name!r}: {len(cells)} cells for {len(header)} columns or repeated")
        rows[name] = cells
    return header, rows


def leaves_of(header: list[str], tree: dict[str, list[str]] | None) -> list[str]:
    if tree is None:
        return header[1:]
    if sorted(header) != sorted({*tree, *(c for v in tree.values() for c in v)}):
        raise ValueError("category tree does not match the header")
    return [c for c in header[1:] if c not in tree]


def area_codes(names: list[str], cat_lad: pd.DataFrame) -> dict[str, str]:
    by_name = {n: c for c, n in zip(cat_lad["region_id"], cat_lad["name"]) if c.startswith("S12")}
    out = {}
    for n in names:
        key = NAME_ALIASES.get(n, n.replace(" & ", " and "))
        if key not in by_name:
            raise ValueError(f"council area {n!r} not found in {LAD_VERSION}")
        out[n] = by_name[key]
    if len(set(out.values())) != len(out):
        raise ValueError("two 2001 council areas matched the same code")
    return out


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    cat_lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    if SCOTLAND_ITL1 not in set(cat_itl["region_id"]):
        raise ValueError(f"{SCOTLAND_ITL1} missing from {ITL_VERSION}")
    rows: list[dict] = []
    labels: dict[str, dict[str, str]] = {}
    for fname, (layer, variable, tree) in TABLES.items():
        header, data = read(RAW / fname)
        idx = {c: i for i, c in enumerate(header)}
        cats = leaves_of(header, tree)
        cas = {n: v for n, v in data.items() if n != SCOTLAND_NAME}
        if SCOTLAND_NAME not in data or len(cas) != N_COUNCIL_AREAS:
            raise ValueError(f"{fname}: {len(cas)} council areas")
        codes = area_codes(sorted(cas), cat_lad)
        for name, cells in data.items():
            if sum(cells[idx[c]] for c in cats) != cells[0] or cells[0] <= 0:
                raise ValueError(f"{fname} {name}: categories do not add up to the total {cells[0]}")
            for agg, parts in (tree or {}).items():
                if sum(cells[idx[p]] for p in parts) != cells[idx[agg]]:
                    raise ValueError(f"{fname} {name}: parts of {agg!r} do not add up to it")
        scot = data[SCOTLAND_NAME]
        for j, c in enumerate(header):
            if sum(v[j] for v in cas.values()) != scot[j]:
                raise ValueError(f"{fname} {c!r}: council areas do not add up to Scotland")
        kept = {codes[n]: v for n, v in cas.items() if int(codes[n][3:]) <= LAST_ORIGINAL_CODE}
        units = [(c, LAD_LEVEL, LAD_VERSION, kept[c]) for c in sorted(kept)]
        units.append((SCOTLAND_ITL1, ITL_LEVEL, ITL_VERSION, scot))
        for rid, lvl, bv, cells in units:
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=c, value=cells[idx[c]], share=cells[idx[c]] / cells[0],
                          source_id=SOURCE_ID) for c in cats if cells[idx[c]]]
        covered = {u[0] for u in units}
        for bv, lvl, ids in ((LAD_VERSION, LAD_LEVEL, cat_lad["region_id"]),
                             (ITL_VERSION, ITL_LEVEL, cat_itl["region_id"])):
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in ids if rid not in covered]
        labels[variable] = {c: c for c in cats}  # published in English
        print(f"{fname} ({variable}): Scotland {scot[0]}, {len(cats)} categories, "
              f"{len(kept)} of {len(cas)} council areas kept")
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    if not have_raw():
        print(f"Missing files in {RAW}; run pipeline/download_nrs_scotland_census2001_timeline.py first")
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
