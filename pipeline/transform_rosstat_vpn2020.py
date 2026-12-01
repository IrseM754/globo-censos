"""Russia, All-Russian Population Census 2020 (held October 2021; Rosstat workbooks) -> common format, by federal subject.

Files: see data/raw/russia/rosstat_vpn2020/SOURCE.md.
  Tom5_tab1_VPN-2020.xlsx  Table 1 «Национальный состав населения»  -> culture/ethnicity   (nationality)
  Tom5_tab6_VPN-2020.xlsx  Table 6 «Население по родному языку»    -> language/mother_tongue («родной язык»)

Each workbook has one sheet per federal subject; column B is the whole population (urban and rural; in Table 1
both sexes). Only the subjects of European Russia drawn by the map are read (the list and its criterion are in
pipeline/transform_boundaries_russia_subjects.py: Russia up to the Urals, including whole the subjects that touch
them; Crimea and Sevastopol, which Rosstat includes, are not read: the map draws them with Ukraine).

Partitions (rule 3: categories as published, nothing estimated or redistributed):
  - nationality: «Все население» (total) = «Указавшие национальную принадлежность» + «Лица, в переписных листах
    которых национальная принадлежность не указана». The stated part is broken down into every nationality at
    indent level 1, including «Указавшие другие ответы о национальной принадлежности» and «Нет национальной
    принадлежности»; rows at indent level 2 are sub-groups already counted in the nationality above them (e.g.
    the Andi inside the Avars) and are not read, so that nothing is counted twice. Both sums are checked on every
    sheet. The not-stated row (16.6 million people in Russia) is kept as its own category.
  - mother tongue: «Указавшие родной язык» = every language listed under «в том числе:» (including «Указавшие
    другие ответы»), plus «Не указавшие родной язык» as its own category; base = stated + not stated, which is
    checked against the total population of Table 1.
`category` = the label as printed by Rosstat, whitespace collapsed; for nationalities, the trailing parenthesised
list of self-designations that Rosstat's classifier counts under the nationality (e.g. «Абазины (абаза)») is
dropped from the label (it stays in the raw workbook; it is sometimes nested or left unclosed, so the name is the
text before the first parenthesis); «Якуты (саха)», whose own parenthesis is part of the name, keeps it. The
OLAP-export sheet of Ingushetia prints «Указавшие другие ответы о национальной принадлежности (не перечисленные
выше)», which also holds the nationalities it does not list: kept as printed, a category of its own. Categories with zero persons in a subject are not written.

Geography: data/boundaries/RUSUBJ2017 (ISO 3166-2 codes). Year 2021 (reference date 1 October 2021).
Writes data/processed/russia_rosstat_vpn2020.csv.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_russia_subjects import BOUNDARY_VERSION, LEVEL, SUBJECTS  # noqa: E402

SOURCE_ID = "russia/rosstat_vpn2020"
RAW = schema.RAW_DIR / "russia" / "rosstat_vpn2020"
NATIONALITY_XLSX = RAW / "Tom5_tab1_VPN-2020.xlsx"
LANGUAGE_XLSX = RAW / "Tom5_tab6_VPN-2020.xlsx"
OUT = schema.PROCESSED_DIR / "russia_rosstat_vpn2020.csv"
YEAR = 2021

TOTAL = "Все население"
STATED_NAT = "Указавшие национальную принадлежность"
NOT_STATED_NAT = "Лица, в переписных листах которых национальная принадлежность не указана"
STATED_LANG = "Указавшие родной язык"
LIST_START = "в том числе:"
NOT_STATED_LANG = "Не указавшие родной язык"
# Table 6 spells out two sheet names that Table 1 (and the boundary catalog) abbreviate.
LANGUAGE_SHEET = {"ХМАО": "Ханты-Мансийский АО - Югра", "ЯНАО": "Ямало-Ненецкий АО"}
# Names whose own parenthesis is part of the name (Rosstat prints the list of self-designations after it).
KEEP_PARENTHESIS = {"Якуты (саха)"}


def clean(value) -> str:
    return " ".join(str(value).split())


def number(value) -> int:
    if value is None or (isinstance(value, str) and value.strip() in {"-", "–", "—", ""}):
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    raise ValueError(f"unexpected cell {value!r}")


def nationality_name(label: str) -> str:
    """The nationality's name without Rosstat's parenthesised list of self-designations (which is sometimes nested
    or left unclosed in the workbook): the text before the first parenthesis, «Абазины (абаза)» -> «Абазины»,
    except for a name whose own parenthesis is part of it, «Якуты (саха) (…)» -> «Якуты (саха)»."""
    if label in {STATED_NAT, NOT_STATED_NAT} or label.startswith("Указавшие другие"):
        return label
    for name in KEEP_PARENTHESIS:
        if label.startswith(name):
            return name
    return label.split("(", 1)[0].strip() or label


def sheets(path: Path) -> dict[str, openpyxl.worksheet.worksheet.Worksheet]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # conditional-formatting extension not supported
        wb = openpyxl.load_workbook(path)
    return {clean(name): wb[name] for name in wb.sheetnames}


def parse_nationality(ws) -> tuple[int, list[tuple[str, int]]]:
    if any(str(c.value).startswith("[") for c in ws["A"] if c.value is not None):
        return parse_nationality_olap(ws)
    total = stated = not_stated = None
    items: list[tuple[str, int]] = []
    in_list = False
    for row in ws.iter_rows(min_col=1, max_col=2):
        cell, val = row[0], row[1].value
        if cell.value is None:
            continue
        label = clean(cell.value)
        if label == TOTAL:
            total = number(val)
        elif label == STATED_NAT:
            stated, in_list = number(val), True
        elif label == NOT_STATED_NAT:
            not_stated, in_list = number(val), False
        elif in_list and cell.alignment.indent == 1:
            items.append((nationality_name(label), number(val)))
    if None in (total, stated, not_stated):
        raise ValueError(f"{ws.title}: missing total rows")
    return check_nationality(ws.title, total, stated, not_stated, items)


def parse_nationality_olap(ws) -> tuple[int, list[tuple[str, int]]]:
    """Two sheets (Ingushetia, Krasnoyarsk) are an OLAP export: column A holds the member key of Rosstat's
    nationality hierarchy, B the label, C the figure. [All] = total, [Code03] = stated a nationality, [Code02]
    and [Code01] with an undotted key (&[306] «Нет национальной принадлежности») = the nationalities, [Code01]
    with a dotted key (&[3.7], a sub-group of nationality 3) = sub-groups, not read. These sheets have no
    not-stated row: it is total - stated (by definition the same figure the other sheets print)."""
    total = stated = None
    items: list[tuple[str, int]] = []
    for key, label, val in ws.iter_rows(min_col=1, max_col=3, values_only=True):
        if key is None or not str(key).startswith("["):
            continue
        key, label = str(key), clean(label)
        if key.endswith("[All]"):
            total = number(val)
        elif "[Code03]" in key:
            stated = number(val)
        elif "[Code02]" in key or ("[Code01]" in key and "." not in key.rsplit("&[", 1)[1]):
            items.append((nationality_name(label), number(val)))
    if None in (total, stated):
        raise ValueError(f"{ws.title}: missing total rows")
    return check_nationality(ws.title, total, stated, total - stated, items)


def check_nationality(title: str, total: int, stated: int, not_stated: int,
                      items: list[tuple[str, int]]) -> tuple[int, list[tuple[str, int]]]:
    if total != stated + not_stated:
        raise ValueError(f"{title}: total {total} != stated {stated} + not stated {not_stated}")
    if sum(v for _, v in items) != stated:
        raise ValueError(f"{title}: nationalities sum {sum(v for _, v in items)} != stated {stated}")
    names = [n for n, _ in items]
    if len(set(names)) != len(names):
        raise ValueError(f"{title}: duplicate nationality names after cleaning")
    return total, items + [(NOT_STATED_NAT, not_stated)]


def parse_language(ws) -> tuple[int, list[tuple[str, int]]]:
    stated = not_stated = None
    items: list[tuple[str, int]] = []
    in_list = False
    for row in ws.iter_rows(min_col=1, max_col=2):
        cell, val = row[0], row[1].value
        if cell.value is None:
            continue
        label = clean(cell.value)
        if label == STATED_LANG:
            stated = number(val)
        elif label == LIST_START:
            in_list = True
        elif label == NOT_STATED_LANG:
            not_stated, in_list = number(val), False
        elif in_list:
            items.append((label, number(val)))
    if None in (stated, not_stated):
        raise ValueError(f"{ws.title}: missing total rows")
    if sum(v for _, v in items) != stated:
        raise ValueError(f"{ws.title}: languages sum {sum(v for _, v in items)} != stated {stated}")
    names = [n for n, _ in items]
    if len(set(names)) != len(names):
        raise ValueError(f"{ws.title}: duplicate language names")
    return stated + not_stated, items + [(NOT_STATED_LANG, not_stated)]


def rows_for(code: str, layer: str, variable: str, total: int, items: list[tuple[str, int]]) -> list[dict]:
    return [{"region_id": code, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR,
             "layer": layer, "variable": variable, "category": cat, "value": float(v), "share": v / total,
             "source_id": SOURCE_ID} for cat, v in items if v > 0]


def main() -> int:
    for p in (NATIONALITY_XLSX, LANGUAGE_XLSX):
        if not p.is_file():
            print(f"Missing {p}; run pipeline/download_rosstat_vpn2020.py first")
            return 1
    nat_sheets, lang_sheets = sheets(NATIONALITY_XLSX), sheets(LANGUAGE_XLSX)
    rows = []
    for code, name in SUBJECTS.items():
        lang_name = LANGUAGE_SHEET.get(name, name)
        if name not in nat_sheets or lang_name not in lang_sheets:
            raise ValueError(f"{code}: sheet {name!r} not found")
        total, nat = parse_nationality(nat_sheets[name])
        lang_total, lang = parse_language(lang_sheets[lang_name])
        if lang_total != total:
            raise ValueError(f"{code}: mother-tongue base {lang_total} != total population {total}")
        rows += rows_for(code, "culture", "ethnicity", total, nat)
        rows += rows_for(code, "language", "mother_tongue", total, lang)
    df = pd.DataFrame(rows, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} subjects)")
    for var, g in df.groupby("variable"):
        print(f"  {var}: {g['category'].nunique()} categories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
