"""Cyprus 2011 Census of Population (CYSTAT) -> common format, older year for the timeline (QUESTIONS.md Q84), by
district (CYDIST2021, the geometry of the 2021 census source).

Files: see data/raw/cyprus/cystat_census2011_timeline/SOURCE.md (CYSTAT predefined tables, English edition, .xls).

Modes (rule 3: categories as published, gaps never estimated; sex = Total, age = Total, urban/rural = Total), the
same variables as the 2021 census source (transform_cystat_cyprus.py):
  - culture/country_of_birth     sheets A1b-A1f (one per district; A1a = all districts, used as a check): "CYPRUS",
                                 26 EU countries, 37 other countries, "OTHER COUNTRIES", "NOT STATED"
  - culture/citizenship_country  sheet C2: "CYPRIOTS*" (includes those who stated Cypriot citizenship as their
                                 second citizenship), 26 EU countries, 33 other countries, "OTHER COUNTRIES",
                                 "NOT STATED"
  - language/main_language       sheet D2: the language the respondent stated that s/he speaks best (28 languages,
                                 "Other", "Not stated")
The "EU-COUNTRIES" / "NON EU -COUNTRIES" / "EU CITIZENS" / "NON-EU CITIZENS" subtotals and the totals are left out
(each subtotal is checked against its countries); the leaf categories must add up exactly to the published total
of each district, the five districts to the published all-districts total, and every category of the
all-districts sheet A1a / column "Total" to the sum of the districts. Zero cells are left out (the Ammochostos sheet
A1c does not list Malta, Luxembourg and Congo: checked to be 0 there). Shares are over the enumerated population of
the district (the same base, 840 407, in the three tables; checked).
  - religion/religion            sheet E2, column TOTAL / Total: published for the whole country only, so written
                                 at NUTS 0 only (11 categories as published, "NOT STATED" included; same base).
The ethnic/religious group (sheet F1) covers Cypriot citizens only: not used (as in 2001, QUESTIONS.md Q114).

`category` = the label of CYSTAT's English edition as published (capitals, "*" and spellings such as "AUSTALIA",
"Filippino", "Portugese" included), except "NOTSTATED" in sheet A1c, written "NOT STATED" as in the other five
sheets of the same table. The labels_en.json sidecar normalises capitals and a few spellings (EN_FIXES; as Q36).

Cyprus as a whole (NUTS 0 `CY`, the government-controlled area the census enumerated) gets the published
all-districts figures (sheet A1a, column "Total" of C2 and D2), for the "Countries" view.

Geography: the CYSTAT districts are matched to the CYDIST2021 units by name (district names and codes of table
1891213E of the 2021 census, data/raw/cyprus/cystat_census2021/, via transform_boundaries_cyprus_districts.py). The
2011 municipalities/communities (sheet C2 of the place-of-residence workbook) are checked against the 2021 list, one
by one: Dromolaxia (4012) and Meneou (4013) merged into Dromolaxia - Meneou (4014, Larnaka), and seven small
communities had 2011 residents but none in 2021, so their LAU polygons are part of the CY_DX unit "Areas without
2021 census figures" while their 34 residents of 2011 are counted in their district's figures (DESERTED_BY_2021:
Louroukina 11 and Pano Zodeia 15 in Lefkosia, Kato Kivides 5 in Lemesos, Vretsia 1, Sarama 2, Evretou 3 and
Melandra 2 in Pafos; at most 0.008 % of a district's population; never split or moved: the district figure is shown
as published). Any other difference fails the transform. CY_DX gets an explicit "no data" row in every mode. Year
2011 (census day 1 October 2011).

Writes data/processed/cyprus_cystat_census2011_timeline.csv and cyprus_cystat_census2011_timeline.labels_en.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_cyprus_districts import (  # noqa: E402
    BOUNDARY_VERSION, HIERARCHY, LEVEL, NO_FIGURES_ID, district_id, hierarchy)

RAW = schema.RAW_DIR / "cyprus" / "cystat_census2011_timeline"
DATA_XLS = RAW / "POP_CEN_11-POP_FOREIGN_LANG_RELIG-EN-220419.xls"
PLACE_XLS = RAW / "POP_CEN_11-POP_PLACE_RESID-EN-220419.xls"
OUT = schema.PROCESSED_DIR / "cyprus_cystat_census2011_timeline.csv"
LABELS = OUT.with_name("cyprus_cystat_census2011_timeline.labels_en.json")
SOURCE_ID = "cyprus/cystat_census2011_timeline"
YEAR = 2011
BIRTH_SHEETS = ("A1b", "A1c", "A1d", "A1e", "A1f")
# 2011 community code -> 2021 community code (merger)
MERGED = {"4012": "4014", "4013": "4014"}
# 2011 communities with residents in 2011 but not listed by the 2021 census (their polygons are in CY_DX):
# code -> 2011 population (sheet C2 of the place-of-residence workbook; checked).
DESERTED_BY_2021 = {"1110": 11, "1350": 15, "5303": 5, "6226": 1, "6312": 2, "6313": 3, "6319": 2}
LABEL_FIXES = {"NOTSTATED": "NOT STATED"}   # sheet A1c only; the other sheets of the table write "NOT STATED"
# CYSTAT English label -> display label (spelling only; capitals are normalised separately; as Q36).
EN_FIXES = {
    "CYPRIOTS*": "Cypriots",
    "AUSTALIA": "Australia",
    "PALESTINIAN TERRITORY": "Palestinian territory",
    "NOT STATED": "Not stated",
    "OTHER COUNTRIES": "Other countries",
    "Filippino": "Filipino",
    "Portugese": "Portuguese",
}
SMALL_WORDS = {"of", "the", "and", "including"}


def have_raw() -> bool:
    return DATA_XLS.is_file() and PLACE_XLS.is_file() and HIERARCHY.is_file()


def text(v) -> str:
    return " ".join(str(v).split())


def number(v, where: str) -> float:
    if isinstance(v, float) and v >= 0 and v == int(v):
        return v
    raise ValueError(f"{where}: unexpected value {v!r}")


def display(label: str) -> str:
    if label in EN_FIXES:
        return EN_FIXES[label]
    if not label.isupper():
        return label
    words = re.findall(r"[A-Za-z]+|[^A-Za-z]+", label.lower())
    out, first = [], True
    for w in words:
        if w.isalpha():
            out.append(w if (w in SMALL_WORDS and not first) else w.capitalize())
            first = False
        else:
            out.append(w)
    return "".join(out)


def district_key(label: str) -> str:
    """'LEFKOSIA DISTRICT' / 'Lefkosia District' -> 'LEFKOSIA'."""
    label = text(label).upper()
    if not label.endswith(" DISTRICT"):
        raise ValueError(f"unexpected district label {label!r}")
    return label[: -len(" DISTRICT")]


def tree_partition(items: list[tuple[str, str | None, float]], where: str) -> tuple[float, dict[str, float]]:
    """items = [(group label, member label or None, value)] in sheet order: the first is the total; a group row
    followed by member rows is a subtotal (checked against its members), a group row without members is a leaf.
    Returns (total, {leaf label: value}) with every leaf, zeros included; the leaves must add up to the total."""
    (g0, _, total), rest = items[0], items[1:]
    leaves: dict[str, float] = {}
    i = 0
    while i < len(rest):
        group, member, value = rest[i]
        if member is not None:
            raise ValueError(f"{where}: member row {member!r} outside a group")
        members = []
        j = i + 1
        while j < len(rest) and rest[j][1] is not None:
            members.append(rest[j])
            j += 1
        if members:
            if sum(v for _, _, v in members) != value:
                raise ValueError(f"{where}: subtotal {group!r} {value} != its members")
            for _, m, v in members:
                add(leaves, m, v, where)
        else:
            add(leaves, group, value, where)
        i = j
    if sum(leaves.values()) != total:
        raise ValueError(f"{where}: categories add up to {sum(leaves.values())}, total {total}")
    return total, leaves


def add(leaves: dict[str, float], label: str, value: float, where: str) -> None:
    label = LABEL_FIXES.get(label, label)
    if label in leaves:
        raise ValueError(f"{where}: category {label!r} twice")
    leaves[label] = value


def birth_sheet(sh) -> tuple[str, float, dict[str, float]]:
    """Sheet A1x: (district key or 'ALL', total, leaves) for sex = TOTAL, age = Total."""
    if text(sh.cell_value(3, 3)) != "COUNTRY OF BIRTH" or text(sh.cell_value(4, 4)) != "Total":
        raise ValueError(f"{sh.name}: unexpected header")
    head = text(sh.cell_value(1, 1))
    key = "ALL" if head == "ALL DISTRICTS" else district_key(head)
    items, started = [], False
    for r in range(5, sh.nrows):
        sex, cat, country = (text(x) for x in sh.row_values(r)[1:4])
        value = sh.cell_value(r, 4)
        if sex == "TOTAL":
            started = True
        elif sex:
            break
        if not started or not (cat or country):
            continue
        v = number(value, f"{sh.name} row {r + 1}")
        if cat:
            if country != "Total":
                raise ValueError(f"{sh.name} row {r + 1}: group row with country {country!r}")
            items.append((cat, None, v))
        else:
            items.append(("", country, v))
    if not items or items[0][0] != "TOTAL":
        raise ValueError(f"{sh.name}: first row is not the total")
    total, leaves = tree_partition(items, sh.name)
    return key, total, leaves


def columns_by_district(sh, head_row: int, sub_row: int, first_col: int) -> dict[str, int]:
    """{district key or 'ALL': column of its 'Total'} from a header row of district labels."""
    cols = {}
    for c in range(first_col, sh.ncols):
        label = text(sh.cell_value(head_row, c))
        if not label:
            continue
        if text(sh.cell_value(sub_row, c)) != "Total":
            raise ValueError(f"{sh.name}: column {c} ({label}) does not start with 'Total'")
        cols["ALL" if label == "Total" else district_key(label)] = c
    return cols


def citizenship_sheet(sh) -> dict[str, tuple[float, dict[str, float]]]:
    """Sheet C2: {district key or 'ALL': (total, leaves)}, sex = Total."""
    if text(sh.cell_value(2, 2)) != "CITIZENSHIP":
        raise ValueError("C2: unexpected header")
    cols = columns_by_district(sh, 2, 3, 3)
    rows = []
    for r in range(4, sh.nrows):
        group, member = text(sh.cell_value(r, 1)), text(sh.cell_value(r, 2))
        if not group and not member:
            if rows:
                break
            continue
        rows.append((r, group, member))
    if rows[0][1] != "TOTAL POPULATION":
        raise ValueError("C2: first row is not the total population")
    out = {}
    for key, c in cols.items():
        items = []
        for r, group, member in rows:
            v = number(sh.cell_value(r, c), f"C2 row {r + 1} col {c}")
            if group:
                if r != rows[0][0] and member != "TOTAL":
                    raise ValueError(f"C2 row {r + 1}: group row with member {member!r}")
                items.append((group, None, v))
            else:
                items.append(("", member, v))
        out[key] = tree_partition(items, f"C2 {key}")
    return out


def language_sheet(sh) -> dict[str, tuple[float, dict[str, float]]]:
    """Sheet D2: {district key or 'ALL': (total, leaves)}, sex = TOTAL, urban/rural = Total."""
    if text(sh.cell_value(2, 2)) != "LANGUAGE*":
        raise ValueError("D2: unexpected header")
    cols = columns_by_district(sh, 3, 4, 3)
    rows, started = [], False
    for r in range(5, sh.nrows):
        sex, lang = text(sh.cell_value(r, 1)), text(sh.cell_value(r, 2))
        if sex == "TOTAL":
            started = True
        elif sex:
            break
        if started and lang:
            rows.append((r, lang))
    if rows[0][1] != "Total":
        raise ValueError("D2: first row is not the total")
    out = {}
    for key, c in cols.items():
        items = [(lang, None, number(sh.cell_value(r, c), f"D2 row {r + 1} col {c}")) for r, lang in rows]
        out[key] = tree_partition(items, f"D2 {key}")
    return out


def religion_sheet(sh) -> tuple[float, dict[str, float]]:
    """Sheet E2 (religion by country-of-birth category; whole country only): (total, {religion: value}) from the
    column TOTAL / Total (both sexes, every country of birth)."""
    if (text(sh.cell_value(2, 1)) != "RELIGION" or text(sh.cell_value(3, 2)) != "TOTAL"
            or text(sh.cell_value(4, 2)) != "Total" or text(sh.cell_value(5, 1)) != "TOTAL"):
        raise ValueError("E2: unexpected header")
    total = number(sh.cell_value(5, 2), "E2 total")
    leaves: dict[str, float] = {}
    for r in range(6, sh.nrows):
        label = text(sh.cell_value(r, 1))
        if not label:
            break
        add(leaves, label, number(sh.cell_value(r, 2), f"E2 row {r + 1}"), "E2")
    if sum(leaves.values()) != total:
        raise ValueError(f"E2: religions add up to {sum(leaves.values())}, total {total}")
    return total, leaves


def check_communities(book, district_codes: dict[str, str], totals: dict[str, float]) -> None:
    """2011 communities (place-of-residence sheet C2) vs the 2021 district/community list (see module docstring)."""
    listed = {c: d for d, v in hierarchy(HIERARCHY).items() for c in v["communities"]}
    sh = book.sheet_by_name("C2")
    if text(sh.cell_value(5, 11)) != "Total" or text(sh.cell_value(3, 11)) != "TOTAL POPULATION":
        raise ValueError("place of residence C2: unexpected header")
    by_district: dict[str, float] = {}
    district_rows: dict[str, float] = {}
    deserted: dict[str, float] = {}
    for r in range(6, sh.nrows):
        code = sh.cell_value(r, 1)
        if not isinstance(code, float):
            continue
        code = str(int(code))
        pop = sh.cell_value(r, 11)
        pop = 0.0 if pop == "" else number(pop, f"place of residence C2 row {r + 1}")
        if len(code) == 1:
            district_rows[code] = pop
        elif len(code) == 4:
            new = MERGED.get(code, code)
            if new in listed:
                if listed[new] != code[0]:
                    raise ValueError(f"community {code} changed district")
            elif code in DESERTED_BY_2021:
                deserted[code] = pop
            elif pop > 0:
                raise ValueError(f"community {code} ({text(sh.cell_value(r, 2))}) has 2011 residents and is not in "
                                 "the 2021 list; revise DESERTED_BY_2021")
            by_district[code[0]] = by_district.get(code[0], 0) + pop
    if deserted != {k: float(v) for k, v in DESERTED_BY_2021.items()}:
        raise ValueError(f"deserted communities differ: {deserted}")
    for name, d in district_codes.items():
        if not (by_district.get(d) == district_rows.get(d) == totals[name]):
            raise ValueError(f"district {name}: communities {by_district.get(d)}, district row {district_rows.get(d)},"
                             f" tables {totals[name]}")


def row(rid: str, layer: str, variable: str, category: str, value, share) -> dict:
    return {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def country_row(layer: str, variable: str, category: str, value, share) -> dict:
    """Cyprus as a whole (NUTS 0, government-controlled area): the published all-districts figure."""
    return {"region_id": "CY", "level": "NUTS0", "boundary_version": "NUTS2024", "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def country_gaps(modes) -> list[dict]:
    """'no data' rows for the other countries of the NUTS 0 catalogue (validator coverage), one per (layer, variable)."""
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    return [country_row(layer, variable, schema.NO_DATA_CATEGORY, None, None) | {"region_id": rid}
            for layer, variable in modes for rid in reg.loc[reg["level"] == "NUTS0", "region_id"] if rid != "CY"]


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    """Long-format rows and the English labels sidecar {variable: {CYSTAT label: display label}}."""
    codes = {v["name"].upper(): code for code, v in hierarchy(HIERARCHY).items()}   # district key -> CYSTAT code
    book = xlrd.open_workbook(str(DATA_XLS))
    birth = {}
    for name in ("A1a",) + BIRTH_SHEETS:
        key, total, leaves = birth_sheet(book.sheet_by_name(name))
        birth[key] = (total, leaves)
    tables = {
        ("culture", "country_of_birth"): birth,
        ("culture", "citizenship_country"): citizenship_sheet(book.sheet_by_name("C2")),
        ("language", "main_language"): language_sheet(book.sheet_by_name("D2")),
    }
    out: list[dict] = []
    sidecar: dict[str, dict[str, str]] = {}
    totals_seen = set()
    for (layer, variable), parts in tables.items():
        if set(parts) != set(codes) | {"ALL"}:
            raise ValueError(f"{variable}: districts {sorted(parts)} != {sorted(codes)}")
        country_total, country = parts["ALL"]
        summed: dict[str, float] = {}
        for key in sorted(codes):
            total, leaves = parts[key]
            if total <= 0:
                raise ValueError(f"{variable}, {key}: empty total")
            for c, v in leaves.items():
                summed[c] = summed.get(c, 0) + v
            out += [row(district_id(codes[key]), layer, variable, c, v, v / total) for c, v in leaves.items() if v > 0]
        if sum(parts[k][0] for k in codes) != country_total:
            raise ValueError(f"{variable}: districts do not add up to the all-districts total")
        if {c: v for c, v in summed.items() if v} != {c: v for c, v in country.items() if v}:
            raise ValueError(f"{variable}: districts do not add up to the all-districts column, category by category")
        out += [country_row(layer, variable, c, v, v / country_total) for c, v in country.items() if v > 0]
        totals_seen.add(tuple(parts[k][0] for k in ["ALL", *sorted(codes)]))
        sidecar[variable] = {c: display(c) for c in country}
        out.append(row(NO_FIGURES_ID, layer, variable, schema.NO_DATA_CATEGORY, None, None))
        print(f"{variable}: Cyprus {country_total:.0f}, {len(country)} categories")
    if len(totals_seen) != 1:
        raise ValueError(f"the three tables have different population bases: {totals_seen}")
    # Religion: published for the whole country only (sheet E2) -> NUTS 0 only.
    rel_total, religions = religion_sheet(book.sheet_by_name("E2"))
    if rel_total != birth["ALL"][0]:
        raise ValueError(f"E2: total {rel_total} != enumerated population {birth['ALL'][0]}")
    out += [country_row("religion", "religion", c, v, v / rel_total) for c, v in religions.items() if v > 0]
    sidecar["religion"] = {c: display(c) for c in religions}
    print(f"religion: Cyprus {rel_total:.0f}, {len(religions)} categories (country only)")
    out += country_gaps([*tables, ("religion", "religion")])
    totals = {key: birth[key][0] for key in codes}
    check_communities(xlrd.open_workbook(str(PLACE_XLS)), codes, totals)
    return schema.coerce(pd.DataFrame(out, columns=schema.COLUMNS)), sidecar


def main() -> int:
    if not have_raw():
        print(f"Missing files in {RAW} (run pipeline/download_cystat_cyprus_census2011_timeline.py) or {HIERARCHY} "
              "(run pipeline/download_cystat_cyprus.py)")
        return 1
    df, sidecar = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS.write_text(json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
