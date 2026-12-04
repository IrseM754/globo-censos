"""Moldova 2004 Population Census (BNS) -> common format, older year for the timeline (QUESTIONS.md Q84), by
first-level unit (32 raioane, Chisinau, Balti, ATU Gagauzia).

Files: see data/raw/moldova/bns_census2004_timeline/SOURCE.md (two trilingual Excel workbooks of volume 1).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity   table 7 "Population by nationalities and localities, in territorial aspect" (counts:
                        9 nationalities and "altele, nedeclarata" = others and not stated, published together).
                        Same concept as the 2014 «etnia» (the 2004 tables call it «nationalitate»), same
                        variable key as moldova/bns_census2014_timeline.
  - religion/religion   table 10 "Population by religions, in territorial aspect" (counts: 10 groups, without
                        religion, not stated).
Whole country only (published without any breakdown by place of residence; no raion rows are written):
  - language/mother_tongue, language/language_usually_spoken   table 8, row "Republica Moldova" of each block
                        (6 languages, "altă limbă", "nedeclarată"; Moldovan and Romanian as declared, separately).
  - culture/citizenship table 11, block "Total", column "Total": citizens of the Republic of Moldova (the "of them
                        with double citizenship" row is not a category), citizens of other states split as
                        published into "CIS and Baltic states" and "other countries" (category = parent label +
                        ": " + sub-label), without citizenship, not stated.
  - culture/country_of_birth  migration table 1, block "TOTAL", column "Total": Republic of Moldova, CIS and
                        Baltic countries, other countries, not stated.
  Labels as printed (citizenship with the cedilla letters, as in moldova/bns_census2014_timeline); the languages
  are capitalised and written with the comma-below letters like the other 2004 categories.

Table 7 also has a national-groups-only companion (table 6, 6 groups + "other" + "not stated" separately); table 7
is used because it publishes more groups (Jews, Poles, tigani), as the panel shows the full published breakdown.

`category` = the Romanian label as printed in the header, with two typographic normalisations so that identical
concepts match the 2014 source exactly: the first letter is capitalised (the 2004 headers are lower case, e.g.
"moldoveni" -> "Moldoveni") and the cedilla letters s/t of the 2004 Windows-1250-era files are written with the
standard Romanian comma below (ş -> ș, ţ -> ț; "ruşi" -> "Ruși" as in 2014). Header words broken over lines with a
hyphen are joined ("Penti-" + "costală" -> "Penticostală"). Every header cell is checked against the label.
English display labels (BNS English line, lightly normalised; the 2014 labels where the name is identical) go to
the labels_en.json sidecar.

Geography: unit name as printed in each table (spellings differ: "Municipiu Chişinău", "Municipiul Balţi",
"Raionul Hînceşti", "UTA Găgăuzia", a typo "Raionul ălăraşi" in table 10...) -> ISO 3166-2 code of
data/boundaries/MDRAI2020 through a diacritic-folded match plus explicit spelling variants; all 35 enumerated units
must be found exactly once. Bender and the Left Bank of the Dniester (not enumerated, footnote of table 7) get an
explicit "no data" row in every mode, as in 2014. Every unit row must add up to its published total, and the units
to the published national total. Shares are over the unit's census population. Zero cells are left out.
The published national row ("Republica Moldova", the enumerated territory) -> the whole country "MD" at level NUTS0
on MDADM2024 (drawn at the Countries level), with Bender and the Left Bank as "no data" there too; these rows are
written to a separate <name>_country.csv (their "no data" rows would repeat the keys of the raion level).

Writes <out-dir>/moldova_bns_census2004_timeline.csv, moldova_bns_census2004_timeline_country.csv and
moldova_bns_census2004_timeline.labels_en.json, also copied as ..._country.labels_en.json (default out-dir:
data/processed).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_bns_moldova_census2004_timeline.py [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_moldova_raions import (  # noqa: E402
    BNS_NAMES, BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION, LEVEL, NOT_ENUMERATED)

RAW = schema.RAW_DIR / "moldova" / "bns_census2004_timeline"
WB_NAT = RAW / "7_Populatia_pe_nation_localit_ro.xls"
WB_REL = RAW / "10_Religia_Rne_ro.xls"
WB_LANG = RAW / "8_Nation_Limba_vorbita__materna_ro.xls"
WB_CIT = RAW / "11_Cetatenia_RM_ro.xls"
WB_BIRTH = RAW / "1_Migratia.xls"
NAME = "moldova_bns_census2004_timeline"
SOURCE_ID = "moldova/bns_census2004_timeline"
YEAR = 2004

# Table 7, columns 2..11: (header as printed, starts with; English label)
NATIONALITIES = [
    ("moldoveni", "Moldovans"), ("ucraineni", "Ukrainians"), ("ruşi", "Russians"), ("găgăuzi", "Gagauz"),
    ("bulgari", "Bulgarians"), ("români", "Romanians"), ("evrei", "Jews"), ("polo-nezi", "Poles"),
    ("ţigani", "Roma"), ("altele, nedeclarată", "Others, not stated"),
]
# Table 10, columns 2..13: (Romanian label as printed, header lines joined; first header fragment; English label)
RELIGIONS = [
    ("Ortodoxă", "Ortodoxă", "Orthodox"), ("Baptistă", "Baptistă", "Baptist"),
    ("Adventistă de ziua a şaptea", "Adventistă", "Seventh-day Adventist"),
    ("Penticostală", "Penti-", "Pentecostal"), ("Creştină de rit vechi", "Creştină de", "Old Rite Christian"),
    ("Creştină după Evanghelie", "Creştină", "Evangelical Christian"),
    ("Romano-catolică", "Romano-", "Roman Catholic"),
    ("Evanghelică sinodo prezbiterian", "Evanghe-", "Evangelical Synodal-Presbyterian"),
    ("Alte religii", "Alte", "Other religions"), ("Atei", "Atei", "Atheists"),
    ("Fără religie", "Fără", "Without religion"), ("Nedeclarată", "Nedec-", "Not stated"),
]
# Table 8, columns after "Total": (header as printed, lines joined; English label)
LANGUAGES = [("moldovenească", "Moldavian"), ("ucraineană", "Ukrainian"), ("rusă", "Russian"),
             ("găgăuză", "Gagauz"), ("română", "Romanian"), ("bulgară", "Bulgarian"),
             ("altă limbă", "Other language"), ("nedeclarată", "Not stated")]
LANGUAGE_BLOCKS = [("Limba maternă", "mother_tongue"), ("Limba în care vorbeşte de obicei", "language_usually_spoken")]
# Table 11: (row label as printed, parent label or None, English label); "din aceştea ..." rows are not categories
CITIZEN = "Cetăţeni ai Republicii Moldova"
FOREIGN = "Cetăţeni ai altor state"
CITIZENSHIP = [(CITIZEN, None, "Citizens of Moldova"),
               ("ai ţărilor C.S.I. şi Baltice", FOREIGN, "Citizens of other countries: CIS and Baltic states"),
               ("ai altor ţări", FOREIGN, "Citizens of other countries: other countries"),
               ("Fără cetăţenie", None, "Without citizenship"), ("Nedeclarată", None, "Not stated")]
# Migration table 1: (row label as printed, English label)
BIRTHPLACES = [("Republica Moldova", "Republic of Moldova"), ("Ţările CSI şi Baltice", "CIS and Baltic countries"),
               ("Alte ţări", "Other countries"), ("Nedeclarat", "Not stated")]
COUNTRY_VARIABLES = [("language", "mother_tongue"), ("language", "language_usually_spoken"),
                     ("culture", "citizenship"), ("culture", "country_of_birth")]
# Spelling variants of the 2004 tables that the diacritic fold does not resolve (old î orthography, typo).
VARIANTS = {"hincesti": "MD-HI", "riscani": "MD-RI", "singerei": "MD-SI", "alarasi": "MD-CL",
            "gagauzia": "MD-GA"}


def fold(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()
    for p in ("raionul ", "municipiul ", "municipiu ", "mun. ", "u.t.a. ", "uta "):
        if s.startswith(p):
            s = s[len(p):]
    return s.strip()


FOLDED = {fold(n): code for code, n in BNS_NAMES.items() if code not in NOT_ENUMERATED}


def unit_code(cell) -> str | None:
    name = fold(str(cell))
    return FOLDED.get(name) or VARIANTS.get(name)


def norm_label(s: str) -> str:
    s = s.replace("ş", "ș").replace("ţ", "ț").replace("Ş", "Ș").replace("Ţ", "Ț")
    return s[0].upper() + s[1:]


def num(x) -> int:
    if isinstance(x, float):
        if x != int(x) or x < 0:
            raise ValueError(f"not a count: {x!r}")
        return int(x)
    if isinstance(x, str) and x.strip() in ("-", ""):
        return 0
    raise ValueError(f"unexpected cell {x!r}")


def unit_rows(sheet: xlrd.sheet.Sheet, first_col_total: str) -> tuple[dict[str, list], list]:
    """({ISO code: row} for the 35 enumerated units, national total row)."""
    units, total = {}, None
    for r in range(sheet.nrows):
        row = sheet.row_values(r)
        if str(row[0]).strip().startswith(first_col_total):
            if total is not None:
                raise ValueError(f"{sheet.name}: two total rows")
            total = row
            continue
        code = unit_code(row[0])
        if code is None or not str(row[0]).strip().startswith(("Raion", "Munic", "U")):
            continue
        if code in units:
            raise ValueError(f"{sheet.name}: unit {code} twice")
        units[code] = row
    expected = set(BNS_NAMES) - NOT_ENUMERATED
    if set(units) != expected or total is None:
        raise ValueError(f"units differ: {sorted(set(units) ^ expected)}")
    return units, total


def rows_for(code: str, layer: str, variable: str, items: list[tuple[str, int]], total: int,
             level: str = LEVEL, version: str = BOUNDARY_VERSION) -> list[dict]:
    return [{"region_id": code, "level": level, "boundary_version": version, "year": YEAR,
             "layer": layer, "variable": variable, "category": cat, "value": float(v), "share": v / total,
             "source_id": SOURCE_ID} for cat, v in items if v > 0]


def nodata(code: str, layer: str, variable: str, level: str = LEVEL, version: str = BOUNDARY_VERSION) -> dict:
    return {"region_id": code, "level": level, "boundary_version": version, "year": YEAR,
            "layer": layer, "variable": variable, "category": schema.NO_DATA_CATEGORY, "value": None,
            "share": None, "source_id": SOURCE_ID}


def have_raw() -> bool:
    return all(p.is_file() for p in (WB_NAT, WB_REL, WB_LANG, WB_CIT, WB_BIRTH))


def text(cell) -> str:
    return " ".join(str(cell).split())


def languages() -> dict[str, tuple[int, list[tuple[str, int]]]]:
    """{variable: (published total, [(language, count)])} from the rows "Republica Moldova" of table 8."""
    sh = xlrd.open_workbook(WB_LANG).sheet_by_index(0)
    head = [text(sh.cell_value(5, c)) for c in range(sh.ncols)]
    below = [text(sh.cell_value(6, c)) for c in range(sh.ncols)]
    total_col = head.index("Total")
    cols = list(range(total_col + 1, total_col + 1 + len(LANGUAGES)))
    for c, (ro, _) in zip(cols, LANGUAGES):
        printed = head[c][:-1] + below[c] if head[c].endswith("-") else head[c]
        if printed != ro:
            raise ValueError(f"table 8 col {c}: header {printed!r} is not {ro!r}")
    cats = [norm_label(ro) for ro, _ in LANGUAGES]
    out = {}
    for r in range(sh.nrows - 1):
        for title, variable in LANGUAGE_BLOCKS:
            if text(sh.cell_value(r, 0)).startswith(title + " /"):
                row = sh.row_values(r + 1)
                if text(row[0]) != "Republica Moldova" or variable in out:
                    raise ValueError(f"table 8, {variable}: row {row[0]!r}")
                out[variable] = (num(row[total_col]), list(zip(cats, [num(row[c]) for c in cols])))
    if set(out) != {v for _, v in LANGUAGE_BLOCKS}:
        raise ValueError(f"table 8: blocks {sorted(out)}")
    return out


def block_rows(sheet, first: str, stop: str, labels: list[str]) -> tuple[int, dict[str, int]]:
    """(published total, {label: count}) of the column "Total" for the rows between the row whose label starts
    with `first` (the block total) and the one starting with `stop`. Each label must appear exactly once."""
    total_col = next(c for r in range(12) for c in range(sheet.ncols) if text(sheet.cell_value(r, c)) == "Total")
    start = next(r for r in range(sheet.nrows) if text(sheet.cell_value(r, 0)).startswith(first))
    out: dict[str, int] = {}
    for r in range(start + 1, sheet.nrows):
        label = text(sheet.cell_value(r, 0))
        if label.startswith(stop):
            break
        if label in labels:
            if label in out:
                raise ValueError(f"{sheet.name}: row {label!r} twice")
            out[label] = num(sheet.cell_value(r, total_col))
    else:
        raise ValueError(f"{sheet.name}: no row {stop!r}")
    if set(out) != set(labels):
        raise ValueError(f"{sheet.name}: rows missing: {sorted(set(labels) - set(out))}")
    return num(sheet.cell_value(start, total_col)), out


def citizenship() -> tuple[int, list[tuple[str, int]]]:
    sh = xlrd.open_workbook(WB_CIT).sheet_by_index(0)
    total, got = block_rows(sh, "Total /", "Bărbaţi", [ro for ro, _, _ in CITIZENSHIP] + [FOREIGN])
    if sum(v for (ro, parent, _), v in ((c, got[c[0]]) for c in CITIZENSHIP) if parent == FOREIGN) != got[FOREIGN]:
        raise ValueError("table 11: the groups of foreign citizens do not add up to their total")
    return total, [(f"{parent}: {ro}" if parent else ro, got[ro]) for ro, parent, _ in CITIZENSHIP]


def birthplaces() -> tuple[int, list[tuple[str, int]]]:
    sh = xlrd.open_workbook(WB_BIRTH).sheet_by_index(0)
    total, got = block_rows(sh, "TOTAL", "URBAN", [ro for ro, _ in BIRTHPLACES])
    return total, [(ro, got[ro]) for ro, _ in BIRTHPLACES]


def parse(sheet, first_col_total, cats, first_col, layer, variable, totals) -> list[dict]:
    units, total = unit_rows(sheet, first_col_total)
    out, sums = [], [0] * len(cats)
    nat_total = num(total[1])
    for code, row in units.items():
        vals = [num(v) for v in row[first_col:first_col + len(cats)]]
        t = num(row[1])
        if sum(vals) != t:
            raise ValueError(f"{variable}, {code}: groups add up to {sum(vals)}, published total {t}")
        if code in totals and totals[code] != t:
            raise ValueError(f"{variable}, {code}: total {t} differs from the other table ({totals[code]})")
        totals[code] = t
        sums = [a + b for a, b in zip(sums, vals)]
        out += rows_for(code, layer, variable, list(zip(cats, vals)), t)
    if sum(sums) != nat_total or [num(v) for v in total[first_col:first_col + len(cats)]] != sums:
        raise ValueError(f"{variable}: units do not add up to the national row")
    totals["MD"] = nat_total
    published = [num(v) for v in total[first_col:first_col + len(cats)]]   # the national row as printed
    out += rows_for(COUNTRY_ID, layer, variable, list(zip(cats, published)), nat_total, COUNTRY_LEVEL, COUNTRY_VERSION)
    return out


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    """Long-format rows and the English labels sidecar {variable: {category: English label}}."""
    totals: dict[str, int] = {}
    nat = xlrd.open_workbook(WB_NAT).sheet_by_index(0)
    for i, (ro, _) in enumerate(NATIONALITIES):
        if not str(nat.cell_value(6, 2 + i)).strip().startswith(ro):
            raise ValueError(f"table 7 col {2 + i}: header {nat.cell_value(6, 2 + i)!r} is not {ro!r}")
    eth_cats = [norm_label(ro.replace("polo-nezi", "polonezi")) for ro, _ in NATIONALITIES]
    out = parse(nat, "Republica Moldova -total", eth_cats, 2, "culture", "ethnicity", totals)

    rel = xlrd.open_workbook(WB_REL).sheet_by_index(0)
    for i, (_, frag, _) in enumerate(RELIGIONS):
        col = 2 + i
        cells = [str(rel.cell_value(r, col)).strip() for r in (6, 7)]
        if frag not in cells:
            raise ValueError(f"table 10 col {col}: header {cells!r} lacks {frag!r}")
    rel_cats = [norm_label(ro) for ro, _, _ in RELIGIONS]
    out += parse(rel, "Republica Moldova", rel_cats, 2, "religion", "religion", totals)

    national = dict(languages(), citizenship=citizenship(), country_of_birth=birthplaces())
    for layer, variable in COUNTRY_VARIABLES:
        total, items = national[variable]
        if total != totals["MD"] or sum(v for _, v in items) != total:
            raise ValueError(f"{variable}: categories add up to {sum(v for _, v in items)}, published total "
                             f"{total}, census population {totals['MD']}")
        out += rows_for(COUNTRY_ID, layer, variable, items, total, COUNTRY_LEVEL, COUNTRY_VERSION)
        out += [nodata(code, layer, variable, COUNTRY_LEVEL, COUNTRY_VERSION) for code in sorted(NOT_ENUMERATED)]

    for code in sorted(NOT_ENUMERATED):
        out += [nodata(code, "culture", "ethnicity"), nodata(code, "religion", "religion")]
        out += [nodata(code, "culture", "ethnicity", COUNTRY_LEVEL, COUNTRY_VERSION),
                nodata(code, "religion", "religion", COUNTRY_LEVEL, COUNTRY_VERSION)]

    labels = {"ethnicity": {c: en for c, (_, en) in zip(eth_cats, NATIONALITIES)},
              "religion": {c: en for c, (_, _, en) in zip(rel_cats, RELIGIONS)},
              "mother_tongue": {norm_label(ro): en for ro, en in LANGUAGES},
              "language_usually_spoken": {norm_label(ro): en for ro, en in LANGUAGES},
              "citizenship": {(f"{parent}: {ro}" if parent else ro): en for ro, parent, en in CITIZENSHIP},
              "country_of_birth": dict(BIRTHPLACES)}
    print(f"Census population (both tables) {totals['MD']}")
    return pd.DataFrame(out, columns=schema.COLUMNS), labels


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args()
    if not have_raw():
        print(f"Missing workbooks in {RAW}; run pipeline/download_bns_moldova_census2004_timeline.py first")
        return 1
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{NAME}.csv"
    country = df["level"] == COUNTRY_LEVEL
    df[~country].to_csv(out, index=False)
    df[country].to_csv(args.out_dir / f"{NAME}_country.csv", index=False)
    print(f"Saved: {args.out_dir / f'{NAME}_country.csv'} ({int(country.sum())} rows)")
    lab = args.out_dir / f"{NAME}.labels_en.json"
    text_labels = json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True)
    lab.write_text(text_labels, encoding="utf-8")
    # same labels next to the country file (build_categories.py looks for <processed file stem>.labels_en.json)
    (args.out_dir / f"{NAME}_country.labels_en.json").write_text(text_labels, encoding="utf-8")
    print(f"Saved: {out} ({int((~country).sum())} rows, {df.loc[~country, 'region_id'].nunique()} regions)")
    print(f"Saved: {lab}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
