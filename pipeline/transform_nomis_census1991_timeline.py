r"""Great Britain, 1991 Census (via Nomis; download_nomis_census1991_timeline.py) -> common format, for the first
year of the timeline (QUESTIONS.md Q125: the last census up to 2000; Q84).

Reads   data/raw/uk/nomis_census1991_timeline/*
Writes  data/processed/uk_nomis_census1991_timeline.csv and the .labels_en.json sidecar

Same layers and variables as the 2001 modes (transform_ons_census2001_timeline.py):
  "Ethnic Group" (NM_520_1)      -> culture/ethnicity         the 10 groups of the 1991 question (White, Black
                                    Caribbean, Black African, Black Other, Indian, Pakistani, Bangladeshi, Chinese,
                                    Other Asian, Other Ethnic Group). The three published sub-totals (code 100:
                                    Black, Asian, Chinese/Other) are left out, and so is "Born in Ireland" (code 11),
                                    a count of its own that is not one of the groups (checked: the 10 groups add up
                                    exactly to the published total in every area).
  "Country of Birth" (NM_583_1)  -> culture/country_of_birth  the most detailed published cells that add up: a
                                    parent of the Nomis codelist is replaced by its children only when they add up
                                    to it in every area. "New Commonwealth" is (9 parts); "United Kingdom" is not
                                    (its four parts fall short of it: the people born in the UK with the part not
                                    stated are not published apart), so "United Kingdom" is kept whole. Checked: the
                                    categories add up exactly to the published total in every area.
Religion was not asked in Great Britain in 1991. Categories as published (English). The two datasets have
different published totals; share = value / total of the same dataset and area.

Levels (only published rows; nothing is summed or split):
  ITL1    the 9 English regions, Wales and Scotland of the Nomis "regions" geography (TYPE480), as Nomis publishes
          the 1991 figures for them -> TLC..TLK, TLL, TLM. Northern Ireland (TLN) -> 'no data' (not in the source).
  nation  England = the published E92000001 row of the "countries" geography (TYPE499); Wales and Scotland = their
          region rows re-coded (checked identical to their TYPE499 rows); Northern Ireland -> 'no data' (uk_nation.py).
Local authorities are not written (see the download script).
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

SOURCE_ID = "uk/nomis_census1991_timeline"
RAW = schema.RAW_DIR / "uk" / "nomis_census1991_timeline"
OUT = schema.PROCESSED_DIR / "uk_nomis_census1991_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "uk_nomis_census1991_timeline.labels_en.json"
YEAR = 1991
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
REGION_ITL1 = {f"E1200000{i}": f"TL{c}" for i, c in zip(range(1, 10), "CDEFGHIJK")} | {"W92000004": "TLL",
                                                                                      "S92000003": "TLM"}
# table -> (layer, variable, Nomis dimension)
TABLES = {"ethnic_group": ("culture", "ethnicity", "CELL"),
          "country_of_birth": ("culture", "country_of_birth", "C_COB")}
ETHNIC_SUBTOTAL, ETHNIC_NOT_A_GROUP = 100, {11: "Born in Ireland"}


def have_raw() -> bool:
    return all((RAW / f"{t}_{g}.csv").is_file() for t in TABLES for g in ("TYPE499", "TYPE480")) and \
        all((RAW / f"codelist_{d.lower()}.json").is_file() for _, _, d in TABLES.values())


def codelist(dim: str) -> list[tuple[int, str, int | None]]:
    """(code, label, parent code) in published order."""
    d = json.loads((RAW / f"codelist_{dim.lower()}.json").read_text(encoding="utf-8"))
    return [(int(c["value"]), c["description"]["value"].strip(), c.get("parentcode"))
            for c in d["structure"]["codelists"]["codelist"][0]["code"]]


def read_table(table: str, geo: str, dim: str) -> dict[str, dict[int, int]]:
    """area code -> {category code: count}; the repeated sub-total code of the ethnic group table is left out."""
    out: dict[str, dict[int, int]] = {}
    names: dict[int, str] = {}
    with open(RAW / f"{table}_{geo}.csv", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["DATE"] != str(YEAR) or r["OBS_STATUS_NAME"] != "Normal Value":
                raise ValueError(f"{table} {geo}: unexpected date or status")
            code = int(r[dim])
            if table == "ethnic_group" and code == ETHNIC_SUBTOTAL:
                continue
            cells = out.setdefault(r["GEOGRAPHY_CODE"], {})
            if code in cells or names.setdefault(code, r[f"{dim}_NAME"]) != r[f"{dim}_NAME"]:
                raise ValueError(f"{table} {geo}: duplicate cell {code}")
            cells[code] = int(r["OBS_VALUE"])
    return out


def categories(table: str, dim: str, areas: list[dict[int, int]]) -> dict[int, str]:
    """{code: published label} of the partition (see the module docstring), checked in every area."""
    codes = codelist(dim)
    label = {c: lab for c, lab, _ in codes if not (table == "ethnic_group" and c == ETHNIC_SUBTOTAL)}
    if table == "ethnic_group":
        if {c: label[c] for c in ETHNIC_NOT_A_GROUP} != ETHNIC_NOT_A_GROUP:
            raise ValueError("ethnic group: unexpected codelist")
        part = [c for c in label if c and c not in ETHNIC_NOT_A_GROUP]
    else:
        kids: dict[int, list[int]] = {}
        for c, _, parent in codes:
            if parent not in (None, 0):
                kids.setdefault(int(parent), []).append(c)
        part = []
        for c, _, parent in codes:
            if c == 0 or parent not in (None, 0):
                continue
            if c in kids and all(sum(a[k] for k in kids[c]) == a[c] for a in areas):
                part += kids[c]
            else:
                part.append(c)
    for a in areas:
        if set(a) != set(label) or sum(a[c] for c in part) != a[0] or a[0] <= 0:
            raise ValueError(f"{table}: categories do not add up to the published total")
    return {c: label[c] for c in part}


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    rows: list[dict] = []
    england: list[dict] = []
    labels: dict[str, dict[str, str]] = {}
    for table, (layer, variable, dim) in TABLES.items():
        reg, ctry = read_table(table, "TYPE480", dim), read_table(table, "TYPE499", dim)
        if set(reg) != set(REGION_ITL1) or not {uk_nation.ENGLAND, uk_nation.WALES, uk_nation.SCOTLAND} <= set(ctry):
            raise ValueError(f"{table}: unexpected area codes")
        if ctry[uk_nation.WALES] != reg["W92000004"] or ctry[uk_nation.SCOTLAND] != reg["S92000003"]:
            raise ValueError(f"{table}: Wales or Scotland differ between the two geographies")
        cats = categories(table, dim, [*reg.values(), *ctry.values()])
        eng = ctry[uk_nation.ENGLAND]
        england += uk_nation.england_rows(eng[0], {cats[c]: eng[c] for c in cats}, layer, variable, YEAR, SOURCE_ID)
        for code, cells in sorted(reg.items()):
            rows += [dict(region_id=REGION_ITL1[code], level=ITL_LEVEL, boundary_version=ITL_VERSION, year=YEAR,
                          layer=layer, variable=variable, category=cats[c], value=cells[c],
                          share=cells[c] / cells[0], source_id=SOURCE_ID) for c in cats if cells[c]]
        covered = set(REGION_ITL1.values())
        rows += [dict(region_id=rid, level=ITL_LEVEL, boundary_version=ITL_VERSION, year=YEAR, layer=layer,
                      variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for rid in cat_itl["region_id"] if rid not in covered]
        labels[variable] = {v: v for v in cats.values()}   # published in English
        print(f"{table} ({variable}): {len(cats)} categories; England {eng[0]}, Wales {reg['W92000004'][0]}, "
              f"Scotland {reg['S92000003'][0]}")
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    nation = uk_nation.nation_rows(df, pd.DataFrame(england, columns=schema.COLUMNS))
    return pd.concat([df, nation], ignore_index=True), labels


def main() -> int:
    if not have_raw():
        print("raw files missing: run pipeline/download_nomis_census1991_timeline.py")
        return 1
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
