"""Moldova 2014 census (BNS) -> common format, older year for the timeline (QUESTIONS.md Q84; retired as the
newest source by the 2024 census in commit ed17765 and brought back under a _timeline source id), by first-level unit (32 raioane, Chisinau, Balti, ATU Gagauzia).

Files: see data/raw/moldova/bns_census2014_timeline/SOURCE.md (two trilingual Excel workbooks).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity                  sheet 12 (ethnic structure, «etnia»)
  - language/mother_tongue             sheet 13 («limba maternă»)
  - language/language_usually_spoken   sheet 14 (language usually used for communication, «limba vorbită de
                                       obicei»; same variable key as Montenegro's "language usually spoken")
  - religion/religion                  sheet 2.1 (counts)
Sheets 12-14 publish, per unit, the population that declared the item and its structure in % of it (8 groups:
the 7 largest and "other"). The percentages are stored at full precision, so count = % x declared / 100 is exact:
the transform fails unless every count is within 1e-6 of an integer and the counts add up to the declared
population. A dash ("-") is a zero cell. "Did not declare" = enumerated population (sheet 2.1, column "Total
population") minus the declared population of the sheet, both published counts; the BNS publishes this
residual itself only for religion (sheet 2.1), so for the other three it is named after that published wording
(Q33). Shares are over the enumerated population. Zero cells are left out, as for the other censuses.

`category` = the Romanian label (first line of the trilingual header, footnote asterisks dropped); the English
display label (BNS English line, lightly normalised; Q33) goes to the labels_en.json sidecar for
build_categories.py. Every header cell is checked to start with the Romanian label.

Geography: unit name as printed by the BNS -> ISO 3166-2 code of data/boundaries/MDRAI2020
(transform_boundaries_moldova_raions.BNS_NAMES). Bender and the Left Bank of the Dniester (not enumerated by the
2014 census) get an explicit "no data" row in every mode. Year 2014 (census day 12 May 2014).
The published "Total" row of every sheet (the enumerated territory; same arithmetic checks as the units) -> the whole
country "MD" at level NUTS0 on MDADM2024 (drawn at the Countries level), with Bender and the Left Bank as "no data"
there too; these rows go to moldova_bns_census2014_timeline_country.csv (their "no data" rows would repeat the keys
of the raion level).

Citizenship (sheet 3 of the communes workbook, "Persons by citizenship, age group, sex and areas") is published for
the whole country only: citizens of the Republic of Moldova, citizens of other states, without citizenship (they add
up to the enumerated population, checked) -> culture/citizenship for the country. The "of which, hold dual
citizenship" row is part of the citizens of Moldova and is not a category (nothing is subtracted).

Writes data/processed/moldova_bns_census2014_timeline.csv, moldova_bns_census2014_timeline_country.csv and the
labels_en.json sidecar of each (same content).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_moldova_raions import (  # noqa: E402
    BNS_NAMES, BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION, LEVEL, NOT_ENUMERATED)

RAW = schema.RAW_DIR / "moldova" / "bns_census2014_timeline"
WB_MAIN = RAW / "Caracteristici_populatie_RPL_2014_rom_rus_eng.xls"
WB_COMMUNES = RAW / "Caracteristici_populatie_Comune_RPL_2014_rom_rus_eng.xls"
OUT = schema.PROCESSED_DIR / "moldova_bns_census2014_timeline.csv"
OUT_COUNTRY = schema.PROCESSED_DIR / "moldova_bns_census2014_timeline_country.csv"
LABELS = OUT.with_name("moldova_bns_census2014_timeline.labels_en.json")
SOURCE_ID = "moldova/bns_census2014_timeline"
YEAR = 2014
FIRST_ROW = 6          # first data row ("Total") of every sheet used
INT_TOL = 1e-6

# (sheet, layer, variable, [(Romanian label, English label)], residual (Romanian, English))
PERCENT_SHEETS = [
    ("12", "culture", "ethnicity", [
        ("Moldoveni", "Moldovans"), ("Români", "Romanians"), ("Ucraineni", "Ukrainians"), ("Ruși", "Russians"),
        ("Găgăuzi", "Gagauz"), ("Bulgari", "Bulgarians"), ("Romi", "Roma"), ("Alte etnii", "Other ethnicities")],
     ("Populația care nu a declarat etnia", "Did not declare ethnicity")),
    ("13", "language", "mother_tongue", [
        ("Moldovenească", "Moldavian"), ("Română", "Romanian"), ("Ucraineană", "Ukrainian"), ("Rusă", "Russian"),
        ("Găgăuză", "Gagauz"), ("Bulgară", "Bulgarian"), ("Romani", "Romani"), ("Alte limbi", "Other languages")],
     ("Populația care nu a declarat limba maternă", "Did not declare mother tongue")),
    ("14", "language", "language_usually_spoken", [
        ("Moldovenească", "Moldavian"), ("Română", "Romanian"), ("Ucraineană", "Ukrainian"), ("Rusă", "Russian"),
        ("Găgăuză", "Gagauz"), ("Bulgară", "Bulgarian"), ("Romani", "Romani"), ("Alte limbi", "Other languages")],
     ("Populația care nu a declarat limba vorbită de obicei", "Did not declare the language usually spoken")),
]
RELIGION_SHEET = "2.1."
RELIGIONS = [  # columns 3..16 of sheet 2.1, then column 17 = did not declare
    ("Ortodoxă", "Orthodox"), ("Creștină de rit vechi", "Old Rite Christian"), ("Catolică", "Catholic"),
    ("Evanghelică de Confesiune Augustană (Luterană)", "Evangelical Lutheran (Augsburg Confession)"),
    ("Creștină Evanghelic Baptistă", "Evangelical Christian Baptist"),
    ("Creștină după Evanghelie", "Evangelical Christian"), ("Adventistă de Ziua a șaptea", "Seventh-day Adventist"),
    ("Penticostală (Biserica lui Dumnezeu Apostolică)", "Pentecostal (Apostolic Church of God)"),
    ("Martorii lui Iehova", "Jehovah's Witnesses"), ("Iudaism", "Judaism"), ("Islam", "Islam"),
    ("Alte grupări religioase", "Other religious groups"), ("Agnostic", "Agnostic"), ("Ateu", "Atheist"),
]
RELIGION_RESIDUAL = ("Populația care nu a declarat religia", "Did not declare religion")
# sheet 3 of the communes workbook: citizenship, whole country only (first block = total population; column 1 =
# all ages). "din aceştia, au dublă cetăţenie" is an "of which" row of the citizens of Moldova: not a category.
CITIZENSHIP_SHEET = "3"
CITIZENSHIP_TOTAL = "Total populație"
CITIZENSHIP = [("Cetăţeni ai Republicii Moldova", "Citizens of Moldova"),
               ("Cetăţeni ai altor state", "Citizens of other countries"),
               ("Fără cetăţenie", "Without citizenship")]
# English labels: the ones printed in the workbook
CITIZENSHIP_OF_WHICH = "din aceştia, au dublă cetăţenie"


def num(x) -> float:
    if isinstance(x, float):
        return x
    if isinstance(x, str) and x.strip() == "-":
        return 0.0
    raise ValueError(f"unexpected cell {x!r}")


def check_header(cell: str, label: str, where: str) -> None:
    if not str(cell).strip().startswith(label):
        raise ValueError(f"{where}: header {cell!r} does not start with {label!r}")


def unit_rows(sheet: xlrd.sheet.Sheet) -> dict[str, list]:
    """{unit name: row values} for the 35 units (the "Total" row is returned under "Total")."""
    out = {}
    for r in range(FIRST_ROW - 1, sheet.nrows):
        row = sheet.row_values(r)
        name = str(row[0]).strip()
        if name.startswith("Total"):
            out["Total"] = row
        elif name in BNS_NAMES.values():
            out[name] = row
    enumerated = {n for k, n in BNS_NAMES.items() if k not in NOT_ENUMERATED}
    if set(out) != enumerated | {"Total"}:
        raise ValueError(f"sheet {sheet.name}: units {sorted(set(out) ^ (enumerated | {'Total'}))} differ")
    return out


def frame(rid: str, layer: str, variable: str, items: list[tuple[str, float]], total: float) -> list[dict]:
    """Rows of a unit; rid "Total" = the national row -> the whole country (MDADM2024)."""
    level, version = (COUNTRY_LEVEL, COUNTRY_VERSION) if rid == "Total" else (LEVEL, BOUNDARY_VERSION)
    rid = COUNTRY_ID if rid == "Total" else rid
    return [{"region_id": rid, "level": level, "boundary_version": version, "year": YEAR,
             "layer": layer, "variable": variable, "category": cat, "value": float(v),
             "share": v / total, "source_id": SOURCE_ID} for cat, v in items if v > 0]


def nodata(rid: str, layer: str, variable: str, level: str = LEVEL, version: str = BOUNDARY_VERSION) -> dict:
    return {"region_id": rid, "level": level, "boundary_version": version, "year": YEAR,
            "layer": layer, "variable": variable, "category": schema.NO_DATA_CATEGORY, "value": None,
            "share": None, "source_id": SOURCE_ID}


def have_raw() -> bool:
    return WB_MAIN.is_file() and WB_COMMUNES.is_file()


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    """Long-format rows and the English labels sidecar {variable: {Romanian label: English label}}."""
    iso = {name: code for code, name in BNS_NAMES.items()}
    out: list[dict] = []
    labels: dict[str, dict[str, str]] = {}

    rel = xlrd.open_workbook(WB_COMMUNES).sheet_by_name(RELIGION_SHEET)
    for i, (ro, _) in enumerate(RELIGIONS):
        check_header(rel.cell_value(4, 3 + i), ro, f"sheet {RELIGION_SHEET} col {3 + i}")
    check_header(rel.cell_value(3, 17), RELIGION_RESIDUAL[0], f"sheet {RELIGION_SHEET} col 17")
    rel_rows = unit_rows(rel)
    enumerated = {name: num(row[1]) for name, row in rel_rows.items()}
    for name, row in rel_rows.items():
        vals = [num(v) for v in row[3:18]]
        if sum(vals[:-1]) != num(row[2]) or num(row[2]) + vals[-1] != enumerated[name]:
            raise ValueError(f"religion, {name}: groups do not add up to the published totals")
        cats = [ro for ro, _ in RELIGIONS] + [RELIGION_RESIDUAL[0]]
        out += frame(iso.get(name, name), "religion", "religion", list(zip(cats, vals)), enumerated[name])
    labels["religion"] = dict(RELIGIONS + [RELIGION_RESIDUAL])

    book = xlrd.open_workbook(WB_MAIN)
    for sh, layer, variable, cats, residual in PERCENT_SHEETS:
        sheet = book.sheet_by_name(sh)
        for i, (ro, _) in enumerate(cats):
            check_header(sheet.cell_value(5, 2 + i), ro, f"sheet {sh} col {2 + i}")
        for name, row in unit_rows(sheet).items():
            declared = num(row[1])
            raw = [num(p) * declared / 100 for p in row[2:2 + len(cats)]]
            counts = [round(v) for v in raw]
            if max(abs(v - c) for v, c in zip(raw, counts)) > INT_TOL or sum(counts) != declared:
                raise ValueError(f"sheet {sh}, {name}: percentages do not give back exact counts")
            not_declared = enumerated[name] - declared
            if not_declared < 0:
                raise ValueError(f"sheet {sh}, {name}: declared population above the enumerated population")
            items = list(zip([ro for ro, _ in cats], counts)) + [(residual[0], not_declared)]
            out += frame(iso.get(name, name), layer, variable, items, enumerated[name])
        labels[variable] = dict(cats + [residual])

    cit = xlrd.open_workbook(WB_COMMUNES).sheet_by_name(CITIZENSHIP_SHEET)
    block = [cit.row_values(r) for r in range(7, 12)]   # the "Total / Всего / Total" block
    check_header(cit.cell_value(6, 0), "Total", f"sheet {CITIZENSHIP_SHEET} block")
    for row, label in zip(block, [CITIZENSHIP_TOTAL, CITIZENSHIP[0][0], CITIZENSHIP_OF_WHICH,
                                  CITIZENSHIP[1][0], CITIZENSHIP[2][0]]):
        check_header(row[0], label, f"sheet {CITIZENSHIP_SHEET}")
    cit_total = num(block[0][1])
    items = [(CITIZENSHIP[0][0], num(block[1][1])), (CITIZENSHIP[1][0], num(block[3][1])),
             (CITIZENSHIP[2][0], num(block[4][1]))]
    if sum(v for _, v in items) != cit_total or cit_total != enumerated["Total"]:
        raise ValueError(f"citizenship: {sum(v for _, v in items)} != {cit_total} / {enumerated['Total']}")
    out += frame("Total", "culture", "citizenship", items, cit_total)
    out += [nodata(code, "culture", "citizenship", COUNTRY_LEVEL, COUNTRY_VERSION) for code in sorted(NOT_ENUMERATED)]
    labels["citizenship"] = dict(CITIZENSHIP)

    modes = [("religion", "religion")] + [(layer, var) for _, layer, var, _, _ in PERCENT_SHEETS]
    for code in sorted(NOT_ENUMERATED):
        out += [nodata(code, layer, var) for layer, var in modes]
        out += [nodata(code, layer, var, COUNTRY_LEVEL, COUNTRY_VERSION) for layer, var in modes]

    print(f"Enumerated population {enumerated['Total']:.0f}")
    return pd.DataFrame(out, columns=schema.COLUMNS), labels


def main() -> int:
    if not have_raw():
        print(f"Missing workbooks in {RAW}; run pipeline/download_bns_moldova_census2014_timeline.py first")
        return 1
    df, labels = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    country = df["level"] == COUNTRY_LEVEL
    df[~country].to_csv(OUT, index=False)
    df[country].to_csv(OUT_COUNTRY, index=False)
    print(f"Saved: {OUT_COUNTRY} ({int(country.sum())} rows)")
    # the same sidecar next to each file: build_categories.py looks for it by the file name, and citizenship only
    # exists in the country file
    for path in (LABELS, OUT_COUNTRY.with_suffix(".labels_en.json")):
        path.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({int((~country).sum())} rows, {df.loc[~country, 'region_id'].nunique()} regions)")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
