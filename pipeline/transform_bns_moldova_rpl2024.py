"""Moldova 2024 census (BNS, RPL 2024) -> common format, by first-level unit (32 raioane, Chisinau, Balti,
ATU Gagauzia).

File: see data/raw/moldova/bns_rpl2024/SOURCE.md (Anexa_Caracteristici_Etnoculturale_RPL2024.xlsx, Romanian only).
It supersedes the 2014 census (Q48: the most recent official figure wins), with the same four modes and variable
keys, so the 2014 pipeline was retired (it stays in the git history).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity                  sheet 5.4  (usually resident population)
  - language/mother_tongue             sheet 5.13 (usually resident population)
  - language/language_usually_spoken   sheet 5.20 (usually resident population aged 3 and over)
  - religion/religion                  sheet 5.29 (usually resident population)
All four sheets publish counts: per unit the total, every declared category and the population that did not
declare the item. The transform checks that the categories add up exactly to the published total. In the two
language sheets the BNS also prints "Moldovenească sau Română", an analytical column that adds up the
"Moldovenească" and "Română" answers (sheet footnote 3); it is checked against the sum of the two and NOT used
(it would count the same people twice). A dash ("-") is a zero cell; zero cells are left out. Shares are over the
published total of each sheet. Rows of the development regions (Nord, Centru, Sud; no CUATM code) are subtotals
and are skipped.

`category` = the Romanian label as printed in the header (surrounding spaces and footnote digits dropped); the
English display label goes to the labels_en.json sidecar for build_categories.py. There is no English edition of
the annex: labels shared with the 2014 trilingual tables reuse the BNS English of 2014 (Q33); the new ones are
plain translations (Q54).

Geography: unit name as printed by the BNS -> ISO 3166-2 code of data/boundaries/MDRAI2020
(transform_boundaries_moldova_raions.BNS_NAMES, 2014 spelling; the 2024 tables write "î" for "â" in three raioane
and "UTA Găgăuzia"). Bender and the Left Bank of the Dniester (not enumerated) get an explicit "no data" row in
every mode. Year 2024.
The "Total" row of each sheet (published by the BNS for the enumerated territory; checked to add up like every unit)
-> the whole country "MD" at level NUTS0 on MDADM2024 (the union of the enumerated units, drawn at the Countries
level), with Bender and the Left Bank as "no data" there too. These rows go to a separate file, because the
"no data" rows of Bender and the Left Bank would otherwise repeat the (region, mode, year) keys of the raion level.

Writes data/processed/moldova_bns_rpl2024.csv, moldova_bns_rpl2024_country.csv and moldova_bns_rpl2024.labels_en.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_moldova_raions import (  # noqa: E402
    BNS_NAMES, BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION, LEVEL, NOT_ENUMERATED)

RAW = schema.RAW_DIR / "moldova" / "bns_rpl2024"
WORKBOOK = RAW / "Anexa_Caracteristici_Etnoculturale_RPL2024.xlsx"
OUT = schema.PROCESSED_DIR / "moldova_bns_rpl2024.csv"
OUT_COUNTRY = schema.PROCESSED_DIR / "moldova_bns_rpl2024_country.csv"
LABELS = OUT.with_name("moldova_bns_rpl2024.labels_en.json")
SOURCE_ID = "moldova/bns_rpl2024"
YEAR = 2024
NAME_COL, TOTAL_COL = 3, 4          # 1-based columns: unit name, total
# 2024 spelling -> 2014 spelling of BNS_NAMES
NAME_FIXES = {"Rîşcani": "Râşcani", "Sîngerei": "Sângerei", "Hînceşti": "Hânceşti",
              "UTA Găgăuzia": "U.T.A. Găgăuzia"}

# sheet, layer, variable, header row (1-based) of the category labels, first data row ("Total"),
# [(column, Romanian label, English label)], optional analytical column (column, label, [summed columns])
SHEETS = [
    ("5.4", "culture", "ethnicity", 8, 10, [
        (5, "Moldoveni", "Moldovans"), (6, "Români", "Romanians"), (7, "Ucraineni", "Ukrainians"),
        (8, "Ruși", "Russians"), (9, "Găgăuzi", "Gagauz"), (10, "Bulgari", "Bulgarians"),
        (11, "Romi/Țigani", "Roma"), (12, "Alte etnii", "Other ethnicities"),
        (13, "Nu au declarat etnia", "Did not declare ethnicity")], None),
    ("5.13", "language", "mother_tongue", 8, 11, [
        (6, "Moldovenească", "Moldavian"), (7, "Română", "Romanian"), (8, "Ucraineană", "Ukrainian"),
        (9, "Rusă", "Russian"), (10, "Găgăuză", "Gagauz"), (11, "Bulgară", "Bulgarian"),
        (12, "Romani (Țigănească)", "Romani"), (13, "Altă limbă", "Other language"),
        (14, "Nu au declarat limba maternă", "Did not declare mother tongue")],
     (5, "Moldovenească sau Română", [6, 7])),
    ("5.20", "language", "language_usually_spoken", 9, 12, [
        (6, "Moldovenească", "Moldavian"), (7, "Română", "Romanian"), (8, "Ucraineană", "Ukrainian"),
        (9, "Rusă", "Russian"), (10, "Găgăuză", "Gagauz"), (11, "Bulgară", "Bulgarian"),
        (12, "Romani (Țigănească)", "Romani"), (13, "Altă limbă", "Other language"),
        (14, "Nu au declarat limba vorbită de obicei", "Did not declare the language usually spoken")],
     (5, "Moldovenească sau Română", [6, 7])),
    ("5.29", "religion", "religion", 8, 10, [
        (5, "Ortodoxă", "Orthodox"), (6, "Baptistă", "Baptist"), (7, "Martorii lui Iehova", "Jehovah's Witnesses"),
        (8, "Penticostală", "Pentecostal"), (9, "Adventistă", "Adventist"),
        (10, "Creștină după Evanghelie", "Evangelical Christian"),
        (11, "Staroveri (Ortodoxă Rusă de rit vechi)", "Old Believers (Russian Old-Rite Orthodox)"),
        (12, "Islam", "Islam"), (13, "Catolică", "Catholic"), (14, "Alte religii", "Other religions"),
        (15, "Liber cugetător", "Freethinker"), (16, "Agnostic", "Agnostic"), (17, "Ateu", "Atheist"),
        (18, "Fără religie", "No religion"), (19, "Nu au declarat religia", "Did not declare religion")], None),
]


def clean(label) -> str:
    """Header label without surrounding spaces or a trailing footnote digit."""
    return re.sub(r"\s*\d+$", "", " ".join(str(label).split()))


def num(x) -> int:
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        if x != int(x):
            raise ValueError(f"non-integer count {x!r}")
        return int(x)
    if isinstance(x, str) and x.strip() == "-":
        return 0
    raise ValueError(f"unexpected cell {x!r}")


def header_labels(ws, col: int, row: int) -> set[str]:
    """Labels printed in a column around its header row: the BNS prints the 'did not declare' column one row
    higher and the Moldovenească / Română pair one row lower (under the merged analytical heading)."""
    return {clean(ws.cell(r, col).value) for r in (row - 1, row, row + 1) if ws.cell(r, col).value is not None}


def unit_rows(ws, first_row: int) -> dict[str, list]:
    """{unit name (2014 spelling) or 'Total': row values} for the units with a CUATM code and the Total row."""
    enumerated = {n for k, n in BNS_NAMES.items() if k not in NOT_ENUMERATED}
    out = {}
    for row in ws.iter_rows(min_row=first_row, values_only=True):
        name = " ".join(str(row[NAME_COL - 1] or "").split())
        if name == "Total":
            out["Total"] = row
        elif row[NAME_COL - 2] is not None and name:
            name = NAME_FIXES.get(name, name)
            if name not in enumerated:
                raise ValueError(f"sheet {ws.title}: unknown unit {name!r}")
            out[name] = row
    if set(out) != enumerated | {"Total"}:
        raise ValueError(f"sheet {ws.title}: units {sorted(set(out) ^ (enumerated | {'Total'}))} differ")
    return out


def frame(rid: str, layer: str, variable: str, items: list[tuple[str, int]], total: int,
          level: str = LEVEL, version: str = BOUNDARY_VERSION) -> list[dict]:
    return [{"region_id": rid, "level": level, "boundary_version": version, "year": YEAR,
             "layer": layer, "variable": variable, "category": cat, "value": float(v),
             "share": v / total, "source_id": SOURCE_ID} for cat, v in items if v > 0]


def nodata(rid: str, layer: str, variable: str, level: str = LEVEL, version: str = BOUNDARY_VERSION) -> dict:
    return {"region_id": rid, "level": level, "boundary_version": version, "year": YEAR,
            "layer": layer, "variable": variable, "category": schema.NO_DATA_CATEGORY, "value": None,
            "share": None, "source_id": SOURCE_ID}


def main() -> int:
    if not WORKBOOK.is_file():
        print(f"Missing {WORKBOOK}; run pipeline/download_bns_moldova_rpl2024.py first")
        return 1
    iso = {name: code for code, name in BNS_NAMES.items()}
    book = openpyxl.load_workbook(WORKBOOK, data_only=True)
    out: list[dict] = []
    country: list[dict] = []
    labels: dict[str, dict[str, str]] = {}
    totals: dict[str, int] = {}
    for sh, layer, variable, hrow, first, cats, analytic in SHEETS:
        ws = book[sh]
        for col, ro, _ in cats:
            if ro not in header_labels(ws, col, hrow):
                raise ValueError(f"sheet {sh} col {col}: headers {header_labels(ws, col, hrow)} lack {ro!r}")
        if analytic and analytic[1] not in header_labels(ws, analytic[0], hrow):
            raise ValueError(f"sheet {sh}: analytical column header differs")
        for name, row in unit_rows(ws, first).items():
            total = num(row[TOTAL_COL - 1])
            vals = [num(row[col - 1]) for col, _, _ in cats]
            if sum(vals) != total:
                raise ValueError(f"sheet {sh}, {name}: categories add up to {sum(vals)}, total {total}")
            if analytic and num(row[analytic[0] - 1]) != sum(num(row[c - 1]) for c in analytic[2]):
                raise ValueError(f"sheet {sh}, {name}: analytical column is not the sum of its parts")
            if name == "Total":
                totals[variable] = total
                country += frame(COUNTRY_ID, layer, variable, list(zip([ro for _, ro, _ in cats], vals)), total,
                                 COUNTRY_LEVEL, COUNTRY_VERSION)
            else:
                out += frame(iso[name], layer, variable, list(zip([ro for _, ro, _ in cats], vals)), total)
        labels[variable] = {ro: en for _, ro, en in cats}

    for code in sorted(NOT_ENUMERATED):
        out += [nodata(code, layer, var) for _, layer, var, *_ in SHEETS]
        country += [nodata(code, layer, var, COUNTRY_LEVEL, COUNTRY_VERSION) for _, layer, var, *_ in SHEETS]

    df = pd.DataFrame(out, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    pd.DataFrame(country, columns=schema.COLUMNS).to_csv(OUT_COUNTRY, index=False)
    print(f"Saved: {OUT_COUNTRY} ({len(country)} rows)")
    LABELS.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions); totals {totals}")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
