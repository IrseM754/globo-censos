"""Scotland's Census 2011 (National Records of Scotland) by council area -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/uk/nrs_census2011_timeline/*.csv   (download_nrs_scotland_census2011_timeline.py; NRS bulk files)
Writes  data/processed/uk_nrs_census2011_timeline.csv and the .labels_en.json sidecar

The 2011 counterparts of the modes of transform_nrs_scotland.py (census 2022), same layers and variables where the
2011 census asked the same question:
  KS201SC  Ethnic group          -> culture/ethnicity         (19 groups: the published sub-totals "White",
                                                                "Asian, Asian Scottish or Asian British", "African",
                                                                "Caribbean or Black", "Other ethnic groups" left out)
  QS203SC  Country of birth      -> culture/country_of_birth  (most detailed cells: every cell that other cells
                                                                extend, e.g. "Europe" or "Europe: United Kingdom",
                                                                is left out)
  KS209SCb Religion              -> religion/religion         (11, Church of Scotland / Roman Catholic / Other
                                                                Christian separately, as in 2022)
  KS206SC  Language used at home -> language/language_at_home (usual residents aged 3 and over; the six
                                                                "Language other than English used at home: ..."
                                                                cells, labelled as NRS publishes them in DC2119SC:
                                                                "English only", "Gaelic", "Scots", ...)
Scotland's 2011 census asked "Do you use a language other than English at home?", not the 2022 main-language
question, so it goes to its own variable (language_at_home), never mixed with main_language. Passports held were
not asked in 2011: no 2011 counterpart of the 2022 passports mode.

Categories as published (English). 2011 cells are not perturbed (record swapping only): in every row the categories
add up exactly to the published total, and the 32 council areas add up exactly to Scotland (both checked);
share = value / total. Zeros ("-") not written.

Geography: council areas of 2011 by GSS code. ONS/NRS issue a new code whenever an area's boundary changes, so a
2011 code that is still a code of UKLAD2023 has the same territory: 28 council areas are kept. Fife (S12000015),
Perth and Kinross (S12000024), North Lanarkshire (S12000044) and Glasgow City (S12000046) changed boundaries in
2018-2019 (new codes S12000047-S12000050): their 2011 figures do not refer to today's areas -> 'no data' (never
re-estimated). Scotland (S92000003) -> UKITL2021 / ITL1 TLM. Every other UK local authority and ITL1 region ->
'no data' in this source.

Nation level (QUESTIONS.md Q122, uk_nation.py): the Scotland (TLM) ITL1 rows, already the published whole-nation
figures, re-coded to the ONS country code (UKCTRY2023 / nation); the other nations -> 'no data'.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/nrs_census2011_timeline"
RAW = schema.RAW_DIR / "uk" / "nrs_census2011_timeline"
OUT = schema.PROCESSED_DIR / "uk_nrs_census2011_timeline.csv"
LABELS = schema.PROCESSED_DIR / "uk_nrs_census2011_timeline.labels_en.json"
YEAR = 2011
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
SCOTLAND_CODE, SCOTLAND_ITL1 = "S92000003", "TLM"
N_COUNCIL_AREAS_2011 = 32
LANG_PREFIX = "Language other than English used at home: "
# file -> (layer, variable, expected total label, column selection)
TABLES = {
    "KS201SC.csv": ("culture", "ethnicity", "All people", "leaves"),
    "QS203SC.csv": ("culture", "country_of_birth", "All people", "leaves"),
    "KS209SCb.csv": ("religion", "religion", "All people", "all"),
    "KS206SC.csv": ("language", "language_at_home", "All people aged 3 and over", "language_at_home"),
}


def have_raw() -> bool:
    return all((RAW / f).is_file() for f in TABLES)


def number(s: str) -> int:
    s = s.strip().replace(",", "")
    return 0 if s == "-" else int(s)


def read_bulk(path: Path) -> tuple[list[str], dict[str, list[int]]]:
    """(header labels without the first empty cell, {area code: cells}) of an NRS bulk CSV."""
    with path.open(encoding="latin-1", newline="") as f:
        lines = [r for r in csv.reader(f) if r and any(c.strip() for c in r)]
    if lines[0][0].strip():
        raise ValueError(f"{path.name}: unexpected first header cell {lines[0][0]!r}")
    header = [" ".join(c.split()) for c in lines[0][1:]]
    rows = {}
    for r in lines[1:]:
        cells = [number(c) for c in r[1:]]
        if len(cells) != len(header) or r[0] in rows:
            raise ValueError(f"{path.name} {r[0]!r}: {len(cells)} cells for {len(header)} columns or repeated")
        rows[r[0].strip()] = cells
    return header, rows


def select(header: list[str], how: str) -> list[tuple[int, str]]:
    """[(column index, category)] of the partition."""
    cats = header[1:]
    if how == "all":
        out = [(i + 1, c) for i, c in enumerate(cats)]
    elif how == "leaves":
        out = [(i + 1, c) for i, c in enumerate(cats) if not any(o.startswith(c + ": ") for o in cats)]
    elif how == "language_at_home":
        out = [(i + 1, c[len(LANG_PREFIX):]) for i, c in enumerate(cats) if c.startswith(LANG_PREFIX)]
    else:
        raise ValueError(how)
    if len({c for _, c in out}) != len(out):
        raise ValueError(f"duplicated categories: {out}")
    return out


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    cat_lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    lad_ids = set(cat_lad["region_id"])
    if SCOTLAND_ITL1 not in set(cat_itl["region_id"]):
        raise ValueError(f"{SCOTLAND_ITL1} missing from {ITL_VERSION}")
    rows: list[dict] = []
    labels: dict[str, dict[str, str]] = {}
    for fname, (layer, variable, total_label, how) in TABLES.items():
        header, data = read_bulk(RAW / fname)
        if header[0] != total_label:
            raise ValueError(f"{fname}: total column {header[0]!r}, expected {total_label!r}")
        cols = select(header, how)
        cas = {c: v for c, v in data.items() if c.startswith("S12")}
        if set(data) != set(cas) | {SCOTLAND_CODE} or len(cas) != N_COUNCIL_AREAS_2011:
            raise ValueError(f"{fname}: unexpected area codes {sorted(set(data) - set(cas))}, {len(cas)} S12")
        for code, cells in data.items():
            if sum(cells[i] for i, _ in cols) != cells[0] or cells[0] <= 0:
                raise ValueError(f"{fname} {code}: categories add up to {sum(cells[i] for i, _ in cols)}, "
                                 f"total {cells[0]}")
        scot = data[SCOTLAND_CODE]
        for j in range(len(header)):
            if sum(v[j] for v in cas.values()) != scot[j]:
                raise ValueError(f"{fname} {header[j]!r}: council areas do not add up to Scotland")
        units = [(c, LAD_LEVEL, LAD_VERSION, cas[c]) for c in sorted(cas) if c in lad_ids]
        units.append((SCOTLAND_ITL1, ITL_LEVEL, ITL_VERSION, scot))
        for rid, lvl, bv, cells in units:
            total = cells[0]
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=c, value=cells[i], share=cells[i] / total,
                          source_id=SOURCE_ID) for i, c in cols if cells[i]]
        covered = {u[0] for u in units}
        for bv, lvl, ids in ((LAD_VERSION, LAD_LEVEL, cat_lad["region_id"]),
                             (ITL_VERSION, ITL_LEVEL, cat_itl["region_id"])):
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in ids if rid not in covered]
        labels[variable] = {c: c for _, c in cols}  # published in English
        print(f"{fname} ({variable}): Scotland {scot[0]}, {len(cols)} categories, "
              f"{len(units) - 1} of {len(cas)} council areas kept")
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True), labels


def main() -> int:
    if not have_raw():
        print(f"Missing files in {RAW}; run pipeline/download_nrs_scotland_census2011_timeline.py first")
        return 1
    df, labels = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows)")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
