"""Cyprus 2001 Census of Population (CYSTAT) -> common format, older year for the timeline (QUESTIONS.md Q84), by
district (CYDIST2021, the geometry of the 2021 census source).

Files: see data/raw/cyprus/cystat_census2001_timeline/SOURCE.md (Volume I "General Demographic Characteristics",
bilingual PDF with a text layer, Volume IV "Migration", same kind of PDF, and the 2001 municipality/community
workbook).

Text extraction: xpdf `pdftotext -raw -enc UTF-8` (Git for Windows ships xpdf 4 as /mingw64/bin/pdftotext). In that
output each table row is one line, "<Greek label> - <English label> | n| n| ..." (figures with "." as thousands
separator). The Greek labels use a font without a Unicode map and come out garbled, so the label of a row is its
trailing ASCII text (the English label as printed). The column headings are not reliable in the raw text (Greek and
English words interleaved), so the category columns of tables 27-29 are written below and each is checked against
the English words of the heading in the extracted text.

Modes (rule 3: categories as published, English edition; gaps never estimated; males and females, urban + rural):
  - culture/citizenship_country       table 26: country of citizenship. Rows carry CYSTAT country codes (0 Cyprus,
                                      1 EUROPE, 12 EU Countries, 1211 Austria ...): the leaves of the code tree are
                                      the categories; every subtotal is checked against its members, column by
                                      column.
  - culture/place_of_birth            table 27: "In Cyprus", "Abroad", "Not Stated" (no country of birth by district
                                      was published).
  - culture/ethnicity_cypriot_citizens  table 28: ethnic/religious group of the population with Cypriot citizenship
                                      only (the question was asked of Cypriots): "Greek-Cypriots", "Armenians",
                                      "Maronites", "Latin", "Turkish Cypriots", "Not Stated"; shares over the Cypriot
                                      citizens of the district (checked equal to "Cyprus" in table 26).
  - culture/country_of_birth          Volume IV, table 2 ("Population by country of birth and place of birth of
                                      father and mother"), males and females, column "Total": whole country
                                      only (NUTS 0 "CY"; no district table exists). Rows carry codes (1 EUROPE,
                                      11 EU Countries (15), 1101 Austria ... 6 NOT STATED): the leaves of the
                                      code tree are the categories and every subtotal is checked against its
                                      members. The total must be the 689 565 of Volume I and the row "Cyprus"
                                      must equal "In Cyprus" of table 27 ("NOT STATED" also includes the
                                      persons born abroad who did not state their country of birth).
  - religion/religion                 table 29.
  - language/main_language            table 30: "What language does .... speak fluently?", only one (the best spoken)
                                      recorded -- the same concept as the 2011 and 2021 sources.
Every table: urban + rural = total in each district (where urban/rural columns exist), the five districts add up to
the published Cyprus total column by column, and the categories add up to the published total of each district. The
district totals of tables 26, 27, 29 and 30 must be the same (689 565 for Cyprus) and equal the district rows of
the community workbook. Zero cells are left out.

Geography: CYSTAT districts matched to the CYDIST2021 units by name (district codes of table 1891213E of the 2021
census, via transform_boundaries_cyprus_districts.py). The 2001 municipalities/communities (community workbook) are
checked against the 2021 list one by one: mergers Pano Amiantos (5353) + Kato Amiantos (5354) -> Amiantos (5355),
Koloni (6013) -> Geroskipou (6010; a quarter of Geroskipou in the 2011 census), Dromolaxia (4012) + Meneou (4013) ->
Dromolaxia - Meneou (4014); Agios Theodoros (Tillirias) was coded 1462 in 2001 and 1466 later (LAU 2024 CY_1466,
checked by name). Three communities had 2001 residents but are not listed by the 2021 census, so their LAU polygons
are part of the CY_DX unit "Areas without 2021 census figures" while their 34 residents of 2001 are counted in
their district's figures (DESERTED_BY_2021: Agios Theodoros Tillirias 27 in Lefkosia, Kato Kivides 2 in Lemesos,
Evretou 5 in Pafos; at most 0.01 % of a district; never split or moved: the district figure is shown as published).
Any other difference fails the transform. CY_DX gets an explicit "no data" row in every mode. Year 2001 (census day
1 October 2001).

Writes <out-dir>/cyprus_cystat_census2001_timeline.csv and .labels_en.json (default out-dir data/processed).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_cyprus_districts import (  # noqa: E402
    BOUNDARY_VERSION, HIERARCHY, LEVEL, NO_FIGURES_ID, district_id, hierarchy)

RAW = schema.RAW_DIR / "cyprus" / "cystat_census2001_timeline"
VOL1 = RAW / "CENSUS_OF_POPULATION_2001-VOL.1.pdf"
VOL4 = RAW / "POPULATION_CENSUS_2001_VOL4.pdf"
COMMUNITIES_XLS = RAW / "POPULATION_BY_MUNICIPALITY_COMMUNITY-EN.xls"
LAU_CATALOG = schema.BOUNDARIES_DIR / "LAU2024.regions.csv"
STEM = "cyprus_cystat_census2001_timeline"
SOURCE_ID = "cyprus/cystat_census2001_timeline"
YEAR = 2001
DISTRICTS = ["Lefkosia", "Ammochostos", "Larnaka", "Lemesos", "Pafos"]   # order of the rows/columns in Volume I
BIRTH_HEADING = "TABLE 2. POPULATION BY COUNTRY OF BIRTH AND PLACE OF BIRTH OF FATHER AND MOTHER, 1.10.2001"
BIRTH_SECTION = "MALES AND FEMALES"
BIRTH_HOME, BIRTH_NOT_STATED = "Cyprus", "NOT STATED"
HEADINGS = {
    26: "TABLE 26. POPULATION BY SEX, COUNTRY OF CITIZENSHIP, DISTRICT AND URBAN/RURAL AREA, 1.10.2001",
    27: "TABLE 27. POPULATION BY SEX, PLACE OF BIRTH (CYPRUS OR ABROAD) AND PLACE OF RESIDENCE,",
    28: "TABLE 28. POPULATION (CYPRIOTS) BY SEX, ETHNIC GROUP, DISTRICT AND URBAN/RURAL AREA, 1.10.2001",
    29: "TABLE 29. POPULATION BY SEX, RELIGION, DISTRICT AND URBAN/RURAL AREA, 1.10.2001",
    30: "TABLE 30. POPULATION BY SEX, LANGUAGE, DISTRICT AND URBAN/RURAL AREA, 1.10.2001",
}
# category columns (after the total) as printed in the English heading; `words` = the English heading words in the
# order the raw text gives them (checked).
COLUMNS = {
    27: (["In Cyprus", "Abroad", "Not Stated"], ["Total", "In Cyprus", "Abroad", "Not Stated"]),
    28: (["Greek-Cypriots", "Armenians", "Maronites", "Latin", "Turkish Cypriots", "Not Stated"],
         ["TOTAL", "Greek-", "Cypriots", "Armenians", "Maronites", "Latin", "Turkish", "Cypriots", "Not Stated"]),
    # "Orthodox": the capital O is printed in the Greek font (shared with the Greek heading) and extracts garbled
    29: (["Orthodox", "Armenians", "Maronites", "Roman-catholic", "Moslems", "Protestants", "Atheists", "Other",
          "Not Stated"],
         ["Roman-", "Total", "rthodox", "Armenians", "Maronites", "catholic", "Moslems", "Protestants", "Atheists",
          "Other", "Not Stated"]),
}
# 2001 community code -> 2021 community code (mergers and the recoding of Agios Theodoros Tillirias)
MERGED = {"4012": "4014", "4013": "4014", "5353": "5355", "5354": "5355", "6013": "6010", "1462": "1466"}
RECODED_NAMES = {"1466": "Agios Theodoros Tillirias"}   # LAU 2024 name_en, checked
# 2001 communities with residents in 2001 whose (2021) code is not listed by the 2021 census: code -> 2001 population
DESERTED_BY_2021 = {"1462": 27, "5303": 2, "6313": 5}
# CYSTAT English label -> display label (spelling only; as Q36)
EN_FIXES = {
    "NOT STATED": "Not stated",
    "Not Stated": "Not stated",
    "Bosnia and Herzegowina": "Bosnia and Herzegovina",
    "Yungoslavian": "Yugoslavian",
    "Roman-catholic": "Roman Catholic",
    "Moslems": "Muslims",
    "Greek-Cypriots": "Greek Cypriots",
    "FYROM": "Former Yugoslav Republic of Macedonia",   # as the Greek 2001 source ("Π.Γ.Δ.Μ.")
}
NUMBER = re.compile(r"^\d{1,3}(?:\.\d{3})*$")
ASCII_TAIL = re.compile(r"[\x20-\x7e]*$")
# Capitals printed in the Greek font inside an English word (e.g. "Zimbabwe" = Greek Zeta + "imbabwe"): the garbled
# code point -> the Latin capital it stands for (Zeta and Omicron, garbled the same way in the Greek labels).
GREEK_FONT_CAPITALS = {"ǽ": "Z", "ȅ": "O"}


def have_raw() -> bool:
    return (VOL1.is_file() and VOL4.is_file() and COMMUNITIES_XLS.is_file() and HIERARCHY.is_file()
            and LAU_CATALOG.is_file())


def pdf_pages(pdf: Path) -> list[str]:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    probe = subprocess.run([exe, "-v"], capture_output=True, text=True)
    if "Glyph & Cog" not in probe.stdout + probe.stderr:
        raise RuntimeError(f"{exe} is not xpdf's pdftotext (xpdf-tools 4.x expected)")
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True)
    return res.stdout.decode("utf-8").replace("\r", "").split("\f")


def table_pages(pages: list[str], table: int) -> list[list[str]]:
    out = [p.split("\n") for p in pages if HEADINGS[table] in p]
    if not out:
        raise ValueError(f"table {table} not found")
    return out


def to_int(token: str) -> int:
    return int(token.replace(".", ""))


def split_row(line: str) -> tuple[str, list[int]]:
    """(text before the figures, trailing figures) of a line."""
    tokens = line.replace("|", " ").split()
    nums: list[int] = []
    while tokens and NUMBER.match(tokens[-1]):
        nums.insert(0, to_int(tokens.pop()))
    return " ".join(tokens), nums


def parse_label(line: str) -> str:
    """The English label of a row (its trailing ASCII text, see the module docstring)."""
    text, _ = split_row(line)
    m = ASCII_TAIL.search(text)
    label = m.group(0)
    if m.start() > 0 and label[:1].isalpha():
        glyph = text[m.start() - 1]
        if glyph not in GREEK_FONT_CAPITALS:
            raise ValueError(f"label {text!r}: English word starts after an unknown glyph {glyph!r}")
        label = GREEK_FONT_CAPITALS[glyph] + label
    return " ".join(label.strip(" -").split())


def parse_row(line: str) -> tuple[str, list[int]] | None:
    """'<Greek> - English | 1.234| 5| ...' -> ('English', [1234, 5, ...]); None if the line has no figures."""
    nums = split_row(line)[1]
    return (parse_label(line), nums) if nums else None


def check_heading(lines: list[str], table: int) -> None:
    """The English words of the column heading, in the order of the raw text, must be the expected ones."""
    words = COLUMNS[table][1]
    text = " ".join(" ".join(lines).replace("|", " ").split())
    pos = 0
    for w in words:
        i = text.find(w, pos)
        if i < 0:
            raise ValueError(f"table {table}: heading word {w!r} not found in order")
        pos = i + len(w)


def district_block(rows: list[tuple[str, list[int]]], total_label: str, n: int, table: int
                   ) -> tuple[list[int], dict[str, list[int]]]:
    """First row labelled `total_label` followed by the five district rows, each with n figures."""
    for i, (label, nums) in enumerate(rows):
        if label == total_label:
            block = rows[i: i + 6]
            break
    else:
        raise ValueError(f"table {table}: no {total_label!r} row")
    if [lab for lab, _ in block[1:]] != DISTRICTS or any(len(v) != n for _, v in block):
        raise ValueError(f"table {table}: unexpected first block {block}")
    return block[0][1], {lab: v for lab, v in block[1:]}


def simple_table(pages: list[str], table: int, total_label: str) -> tuple[dict[str, int], dict[str, dict[str, int]]]:
    """Tables 27-29 (districts as rows, categories as columns): ({district: total}, {district: {category: value}})."""
    plist = table_pages(pages, table)
    check_heading(plist[0], table)
    cats = COLUMNS[table][0]
    rows = [r for r in map(parse_row, plist[0]) if r]
    country, by_district = district_block(rows, total_label, len(cats) + 1, table)
    totals, parts = {}, {}
    for d, nums in by_district.items():
        if sum(nums[1:]) != nums[0]:
            raise ValueError(f"table {table}, {d}: categories add up to {sum(nums[1:])}, total {nums[0]}")
        totals[d] = nums[0]
        parts[d] = dict(zip(cats, nums[1:]))
    for j in range(len(cats) + 1):
        if sum(v[j] for v in by_district.values()) != country[j]:
            raise ValueError(f"table {table}: districts do not add up to the Cyprus row (column {j})")
    return totals, parts


def check_urban_rural(nums: list[int], where: str) -> list[int]:
    """18 figures = (total, urban, rural) x (Cyprus + 5 districts) -> the 6 totals, checked."""
    if len(nums) != 18:
        raise ValueError(f"{where}: {len(nums)} figures, expected 18")
    tot = nums[0::3]
    for k in range(6):
        if nums[3 * k + 1] + nums[3 * k + 2] != nums[3 * k]:
            raise ValueError(f"{where}: urban + rural != total in column group {k}")
    if sum(tot[1:]) != tot[0]:
        raise ValueError(f"{where}: districts do not add up to the Cyprus total")
    return tot


def language_table(pages: list[str]) -> tuple[dict[str, int], dict[str, dict[str, int]]]:
    """Table 30 (languages as rows, districts as columns), males and females section."""
    lines = table_pages(pages, 30)[0]
    rows, started = [], False
    for line in lines:
        if started and "MALES" in line:
            break
        r = parse_row(line)
        if r is None:
            continue
        label, nums = r
        tot = check_urban_rural(nums, f"table 30 row {label!r}")
        if not started:
            if label != "TOTAL":
                raise ValueError(f"table 30: first row {label!r}")
            started = True
        rows.append((label, tot))
    (_, total), cats = rows[0], rows[1:]
    if len({c for c, _ in cats}) != len(cats):
        raise ValueError("table 30: duplicate language")
    for k in range(6):
        if sum(v[k] for _, v in cats) != total[k]:
            raise ValueError(f"table 30: languages do not add up to the total (column group {k})")
    totals = dict(zip(DISTRICTS, total[1:]))
    parts = {d: {c: v[i + 1] for c, v in cats} for i, d in enumerate(DISTRICTS)}
    return totals, parts


def citizenship_table(pages: list[str]) -> tuple[dict[str, int], dict[str, dict[str, int]], int]:
    """Table 26, males and females pages: ({district: total}, {district: {country: value}}, number of leaves)."""
    nodes: list[tuple[str, str, list[int]]] = []     # (code, label, 6 totals) in sheet order
    total = None
    # The table runs males and females (7 pages; the sub-heading of the 4th reads "URBAN AND RURAL"), then males,
    # then females: read the pages before the first "- MALES" sub-heading (completeness checked by the totals).
    for lines in table_pages(pages, 26):
        if any(re.search(r"[-–]\s*MALES$", line.rstrip()) for line in lines[:8]):
            break
        code = None
        for line in lines:
            m = re.match(r"^\|(\d+)\s", line)
            if m:
                if code is not None:
                    raise ValueError(f"table 26: code {code} without a data row")
                code = m.group(1)
                continue
            r = parse_row(line)
            if r is None:
                continue
            label, nums = r
            tot = check_urban_rural(nums, f"table 26 row {label!r}")
            if code is None:
                if label != "TOTAL" or total is not None:
                    raise ValueError(f"table 26: row {label!r} without a code")
                total = tot
            else:
                nodes.append((code, label, tot))
                code = None
    if total is None or not nodes:
        raise ValueError("table 26: males and females section not found")
    codes = [c for c, _, _ in nodes]
    if len(set(codes)) != len(codes):
        raise ValueError("table 26: duplicate code")
    by_code = {c: (lab, v) for c, lab, v in nodes}

    def parent(c: str) -> str | None:
        for k in range(len(c) - 1, 0, -1):
            if c[:k] in by_code:
                return c[:k]
        return None

    children: dict[str | None, list[str]] = {}
    for c in codes:
        children.setdefault(parent(c), []).append(c)
    for p, kids in children.items():
        expected = total if p is None else by_code[p][1]
        for k in range(6):
            if sum(by_code[c][1][k] for c in kids) != expected[k]:
                raise ValueError(f"table 26: members of {p or 'TOTAL'} do not add up (column group {k})")
    leaves = [c for c in codes if c not in children]
    labels = [by_code[c][0] for c in leaves]
    if len(set(labels)) != len(labels):
        raise ValueError("table 26: duplicate country label")
    totals = dict(zip(DISTRICTS, total[1:]))
    parts = {d: {by_code[c][0]: by_code[c][1][i + 1] for c in leaves} for i, d in enumerate(DISTRICTS)}
    return totals, parts, len(leaves)


def code_tree(nodes: list[tuple[str, str, int]], total: int, where: str) -> list[tuple[str, int]]:
    """(code, label, value) rows in printed order -> [(label, value)] of the leaves of the code tree (a code's parent
    is its longest proper prefix that is itself a code); every subtotal must equal the sum of its members."""
    codes = [c for c, _, _ in nodes]
    if len(set(codes)) != len(codes):
        raise ValueError(f"{where}: duplicate code")
    by_code = {c: (lab, v) for c, lab, v in nodes}
    children: dict[str | None, list[str]] = {}
    for c in codes:
        parent = next((c[:k] for k in range(len(c) - 1, 0, -1) if c[:k] in by_code), None)
        children.setdefault(parent, []).append(c)
    for p, kids in children.items():
        if sum(by_code[c][1] for c in kids) != (total if p is None else by_code[p][1]):
            raise ValueError(f"{where}: members of {p or 'TOTAL'} do not add up")
    leaves = [by_code[c] for c in codes if c not in children]
    if len({lab for lab, _ in leaves}) != len(leaves):
        raise ValueError(f"{where}: duplicate label")
    return leaves


def birth_table(pages: list[str]) -> tuple[int, dict[str, int]]:
    """Volume IV, table 2, males and females pages: (total, {country of birth: persons}) from the column "Total"
    (the first figure of each row; the other columns, place of birth of the parents, have blank cells). A row is a
    line "<code> <Greek label>" followed by a line "<English label> <figures>"."""
    nodes: list[tuple[str, str, int]] = []
    total = None
    for page in pages:
        lines = page.split("\n")
        if BIRTH_HEADING not in lines or not any(ln.rstrip().endswith("- " + BIRTH_SECTION) for ln in lines):
            continue
        if "COUNTRY OF BIRTH" not in page or not any(ln.startswith("Total Cyprus EU(15)") for ln in lines):
            raise ValueError("Volume IV table 2: unexpected column heading")
        code = None
        for line in lines:
            m = re.match(r"^(\d+) \D", line)
            if m and code is None:
                code = m.group(1)
                continue
            if code is None and not line.startswith("TOTAL "):
                continue
            nums = split_row(line)[1]
            if not nums:
                raise ValueError(f"Volume IV table 2: code {code} without a data row")
            if code is None:
                if total is not None:
                    raise ValueError("Volume IV table 2: two TOTAL rows")
                total = nums[0]
            else:
                nodes.append((code, line, nums[0]))
                code = None
    if total is None:
        raise ValueError("Volume IV table 2: males and females section not found")
    leaves = code_tree(nodes, total, "Volume IV table 2")
    return total, {parse_label(line): v for line, v in leaves}


def check_communities(listed: dict[str, str], district_codes: dict[str, str], totals: dict[str, int]) -> None:
    """2001 communities (community workbook) vs the 2021 district/community list (see module docstring)."""
    with LAU_CATALOG.open(encoding="utf-8") as f:
        lau = {r["region_id"]: r["name_en"] for r in csv.DictReader(f)}
    for code, name in RECODED_NAMES.items():
        if lau.get(f"CY_{code}") != name:
            raise ValueError(f"LAU 2024 CY_{code} is not {name!r}")
    book = xlrd.open_workbook(str(COMMUNITIES_XLS))
    by_district: dict[str, float] = {}
    district_rows: dict[str, float] = {}
    deserted: dict[str, float] = {}
    for sh in book.sheets():
        if "TOTAL" not in str(sh.cell_value(9, 8)) or "POPULATION" not in str(sh.cell_value(10, 8)):
            raise ValueError(f"community workbook {sh.name}: unexpected header")
        for r in range(sh.nrows):
            m = re.match(r"^(\d+)\s+\S", str(sh.cell_value(r, 0)).strip())
            if not m:
                continue
            code = m.group(1)
            pop = sh.cell_value(r, 8)
            pop = 0.0 if pop == "" else float(pop)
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
                    raise ValueError(f"community {code} has 2001 residents and is not in the 2021 list; "
                                     "revise DESERTED_BY_2021")
                if new in RECODED_NAMES and new in listed:
                    raise ValueError(f"recoded community {new} is listed in 2021")
                by_district[code[0]] = by_district.get(code[0], 0) + pop
    if deserted != {k: float(v) for k, v in DESERTED_BY_2021.items()}:
        raise ValueError(f"deserted communities differ: {deserted}")
    for name, d in district_codes.items():
        if not (by_district.get(d) == district_rows.get(d) == totals[name]):
            raise ValueError(f"district {name}: communities {by_district.get(d)}, district row {district_rows.get(d)},"
                             f" tables {totals[name]}")


def display(label: str) -> str:
    return EN_FIXES.get(label, label)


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


# Variables written to the output. Tables 27 (born in Cyprus / abroad, three groups only) and 28
# (ethnic group of Cypriot citizens only) are parsed and checked but not published for now
# (QUESTIONS.md Q114): no map mode fits a base of Cypriot citizens only, and the full country of
# birth is published for the whole country (Volume IV, table 2; 2011 and 2021 also by district).
PUBLISHED = {"citizenship_country", "religion", "main_language"}


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    h = hierarchy(HIERARCHY)
    codes = {v["name"]: code for code, v in h.items()}
    if sorted(codes) != sorted(DISTRICTS):
        raise ValueError(f"2021 districts {sorted(codes)} != {DISTRICTS}")
    listed = {c: d for d, v in h.items() for c in v["communities"]}
    pages = pdf_pages(VOL1)
    cit_totals, cit, n_countries = citizenship_table(pages)
    tables = {
        ("culture", "citizenship_country"): (cit_totals, cit),
        ("culture", "place_of_birth"): simple_table(pages, 27, "Total"),
        ("culture", "ethnicity_cypriot_citizens"): simple_table(pages, 28, "TOTAL"),
        ("religion", "religion"): simple_table(pages, 29, "Total"),
        ("language", "main_language"): language_table(pages),
    }
    population = cit_totals
    for key in [("culture", "place_of_birth"), ("religion", "religion"), ("language", "main_language")]:
        if tables[key][0] != population:
            raise ValueError(f"{key[1]}: district totals {tables[key][0]} != table 26 {population}")
    cypriots = {d: cit[d]["Cyprus"] for d in DISTRICTS}
    if tables[("culture", "ethnicity_cypriot_citizens")][0] != cypriots:
        raise ValueError("table 28: Cypriots by district != 'Cyprus' citizens of table 26")
    check_communities(listed, codes, population)
    birth_total, birth = birth_table(pdf_pages(VOL4))
    by_place = {c: sum(tables[("culture", "place_of_birth")][1][d][c] for d in DISTRICTS)
                for c in COLUMNS[27][0]}
    # "NOT STATED" (735) = "Not Stated" of table 27 (713) + those born abroad without a stated country
    if (birth_total, birth[BIRTH_HOME]) != (sum(population.values()), by_place["In Cyprus"]) \
            or birth[BIRTH_NOT_STATED] < by_place["Not Stated"]:
        raise ValueError("Volume IV table 2 differs from Volume I table 27")
    out: list[dict] = []
    sidecar: dict[str, dict[str, str]] = {}
    for (layer, variable), (totals, parts) in tables.items():
        if variable not in PUBLISHED:
            continue
        cats: list[str] = []
        for d in DISTRICTS:
            for c, v in parts[d].items():
                if c not in cats:
                    cats.append(c)
                if v > 0:
                    out.append(row(district_id(codes[d]), layer, variable, c, float(v), v / totals[d]))
        # Cyprus as a whole (NUTS 0): every parser has checked that the districts add up, cell by cell, to the
        # published Cyprus row / column, so these sums are the published all-districts figures.
        country_total = sum(totals.values())
        for c in cats:
            v = sum(parts[d].get(c, 0) for d in DISTRICTS)
            if v > 0:
                out.append(country_row(layer, variable, c, float(v), v / country_total))
        sidecar[variable] = {c: display(c) for c in cats}
        out.append(row(NO_FIGURES_ID, layer, variable, schema.NO_DATA_CATEGORY, None, None))
        print(f"{variable}: Cyprus {sum(totals.values())}, {len(cats)} categories")
    # Country of birth: published for Cyprus as a whole only (Volume IV, table 2)
    out += [country_row("culture", "country_of_birth", c, float(v), v / birth_total)
            for c, v in birth.items() if v > 0]
    sidecar["country_of_birth"] = {c: display(c) for c in birth}
    print(f"country_of_birth: Cyprus {birth_total}, {len(birth)} categories")
    out += country_gaps([k for k in tables if k[1] in PUBLISHED] + [("culture", "country_of_birth")])
    print(f"citizenship: {n_countries} leaf categories in the code tree")
    return schema.coerce(pd.DataFrame(out, columns=schema.COLUMNS)), sidecar


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    if not have_raw():
        print(f"Missing files in {RAW} (run pipeline/download_cystat_cyprus_census2001_timeline.py), {HIERARCHY} "
              f"(run pipeline/download_cystat_cyprus.py) or {LAU_CATALOG}")
        return 1
    df, sidecar = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{STEM}.csv"
    df.to_csv(out, index=False)
    (args.out_dir / f"{STEM}.labels_en.json").write_text(
        json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {out} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
