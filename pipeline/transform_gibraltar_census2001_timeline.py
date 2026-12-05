"""Census of Gibraltar 2001 (HM Government of Gibraltar, Statistics Office) -> common format, first step of the
timeline (QUESTIONS.md Q125).

Reads   data/raw/gibraltar/census2001_timeline/census_of_gibraltar_2001.pdf (download_gibraltar_census2001_timeline.py)
Writes  <out-dir>/gibraltar_census2001_timeline.csv and the .labels_en.json sidecar; <out-dir> = data/processed.

Usually-resident population on census night, 12 November 2001 (27,495). Gibraltar is drawn as one unit, as the
2022 census (QUESTIONS.md Q43 = A). Modes (rule 3: categories exactly as printed, nothing estimated):
  - culture/country_of_birth      Table 3 "Population by Place of Birth, Nationality and Sex", All Nationalities
                                  Total column: Gibraltar, U.K., Morocco, Spain, Other EU, Other
  - culture/citizenship_country   Table 4 c "Total Population by Religion and Nationality", TOTAL row: Gibraltarian,
                                  Other British, Moroccan, Spanish, Other EU, Other (the census's nationality groups)
  - religion/religion             Table 4 c, each religion row summed over the six nationality groups: Roman
                                  Catholic, Church of England, Other Christian, Moslem, Jewish, Hindu, Other, None

Text comes from `pdftotext -raw -enc UTF-8` (xpdf, shipped with Git for Windows). The raw text keeps every table row
on one line but scrambles the headers, so rows are found by their printed labels, in table order. Checks before
anything is written:
  - Table 3: each row is 6 male/female pairs plus the All Nationalities male, female and total; males and females
    add up across nationalities, M + F = total, and the TOTAL row equals the column sums;
  - Tables 4 a, 4 b and 4 c (three blocks with the same row labels, in that order): 4 a + 4 b = 4 c cell by cell;
    a row may carry its printed All Nationalities figure as a seventh number, which must equal the row sum; the
    TOTAL row equals the column sums;
  - the three modes give the same population, and the nationality groups of Table 4 c equal the M + F totals of
    Table 3.
English labels: the census is published in English; "U.K." -> "UK", "Moslem" -> "Muslim", "None" -> "No religion"
(the forms of the 2022 report).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_gibraltar_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

SOURCE_ID = "gibraltar/census2001_timeline"
PDF = schema.RAW_DIR / "gibraltar" / "census2001_timeline" / "census_of_gibraltar_2001.pdf"
STEM = "gibraltar_census2001_timeline"
YEAR = 2001

NATIONALITIES = ["Gibraltarian", "Other British", "Moroccan", "Spanish", "Other EU", "Other"]
BIRTHPLACES = ["Gibraltar", "U.K.", "Morocco", "Spain", "Other EU", "Other"]
RELIGIONS = ["Roman Catholic", "Church of England", "Other Christian", "Moslem", "Jewish", "Hindu", "Other", "None"]
LABELS_EN = {
    "country_of_birth": {"U.K.": "UK"},
    "religion": {"Moslem": "Muslim", "None": "No religion"},
}
T3_TITLE = "Table 3: Population by Place of Birth, Nationality and Sex"
T4_TITLES = ["Table 4 a: Male Population by Religion and Nationality",
             "Table 4 b: Female Population by Religion and Nationality",
             "Table 4 c: Total Population by Religion and Nationality"]
NUM = r"(?:\d{1,3}(?:,\d{3})*|-)"


def have_raw() -> bool:
    return PDF.is_file()


def to_int(s: str) -> int:
    return 0 if s == "-" else int(s.replace(",", ""))


def raw_lines(pdf: Path) -> list[str]:
    """All lines of the pages that print Table 3 and Tables 4 a-c, in page order."""
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True)
    pages = [p for p in res.stdout.decode("utf-8").split("\f")
             if any(t in p for t in [T3_TITLE, *T4_TITLES])]
    text = "\n".join(pages)
    for t in [T3_TITLE, *T4_TITLES]:
        if text.count(t) != 1:
            raise ValueError(f"{t!r} found {text.count(t)} times")
    return [" ".join(ln.split()) for ln in text.splitlines()]


def row(line: str, label: str) -> list[int] | None:
    m = re.fullmatch(rf"{re.escape(label)}((?: {NUM})+)", line)
    return [to_int(x) for x in m.group(1).split()] if m else None


def rows_in_order(lines: list[str], labels: list[str], start: int = 0) -> tuple[list[list[int]], int]:
    """The rows `labels` + TOTAL, consecutive table rows found in that order from line `start`."""
    out, i = [], start
    for label in [*labels, "TOTAL"]:
        while i < len(lines) and row(lines[i], label) is None:
            i += 1
        if i == len(lines):
            raise ValueError(f"row {label!r} not found after line {start}")
        out.append(row(lines[i], label))
        i += 1
    return out, i


def place_of_birth(lines: list[str]) -> tuple[dict[str, int], list[int]]:
    rows, _ = rows_in_order(lines, BIRTHPLACES)
    n = 2 * len(NATIONALITIES) + 3
    if any(len(r) != n for r in rows):
        raise ValueError(f"Table 3: expected {n} figures per row: {rows}")
    for r in rows:
        if sum(r[0:-3:2]) != r[-3] or sum(r[1:-3:2]) != r[-2] or r[-3] + r[-2] != r[-1]:
            raise ValueError(f"Table 3: row does not add up: {r}")
    if [sum(c) for c in zip(*rows[:-1])] != rows[-1]:
        raise ValueError("Table 3: TOTAL row is not the sum of the rows")
    by_nationality = [rows[-1][2 * k] + rows[-1][2 * k + 1] for k in range(len(NATIONALITIES))]
    return {b: r[-1] for b, r in zip(BIRTHPLACES, rows[:-1])}, by_nationality


def religion_blocks(lines: list[str]) -> list[list[list[int]]]:
    """Tables 4 a, 4 b, 4 c: three blocks of religion rows by the six nationality groups (+ TOTAL row)."""
    blocks, i = [], 0
    k = len(NATIONALITIES)
    for _ in T4_TITLES:
        rows, i = rows_in_order(lines, RELIGIONS, i)
        clean = []
        for r in rows:
            if len(r) == k + 1 and sum(r[:k]) == r[k]:
                r = r[:k]  # the printed All Nationalities figure, checked
            if len(r) != k:
                raise ValueError(f"Table 4: unexpected row {r}")
            clean.append(r)
        if [sum(c) for c in zip(*clean[:-1])] != clean[-1]:
            raise ValueError("Table 4: TOTAL row is not the sum of the religions")
        blocks.append(clean)
    a, b, c = blocks
    if any(x + y != z for ra, rb, rc in zip(a, b, c) for x, y, z in zip(ra, rb, rc)):
        raise ValueError("Table 4: male + female != total")
    return blocks


def transform() -> tuple[pd.DataFrame, dict]:
    lines = raw_lines(PDF)
    i3 = next(k for k, ln in enumerate(lines) if ln == "Place of Birth")
    birth, by_nat3 = place_of_birth(lines[i3:])
    i4 = next(k for k, ln in enumerate(lines) if ln == "Religion")
    total4 = religion_blocks(lines[i4:])[2]
    nationality = dict(zip(NATIONALITIES, total4[-1]))
    religion = {r: sum(v) for r, v in zip(RELIGIONS, total4[:-1])}
    if list(nationality.values()) != by_nat3:
        raise ValueError("nationality groups of Table 4 c differ from Table 3")
    totals = {sum(birth.values()), sum(nationality.values()), sum(religion.values())}
    if len(totals) != 1:
        raise ValueError(f"the three tables give different populations: {totals}")
    total = totals.pop()
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    if list(reg.loc[reg["level"] == LEVEL, "region_id"]) != [REGION_ID]:
        raise ValueError(f"{BOUNDARY_VERSION}: unexpected regions")
    rows = []
    for layer, variable, items in [("culture", "country_of_birth", birth),
                                   ("culture", "citizenship_country", nationality),
                                   ("religion", "religion", religion)]:
        rows += [dict(region_id=REGION_ID, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR, layer=layer,
                      variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                 for c, v in items.items() if v]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), json.loads(json.dumps(LABELS_EN))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels = transform()
    out = args.out_dir / f"{STEM}.csv"
    df.to_csv(out, index=False)
    (args.out_dir / f"{STEM}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(out, len(df), "rows")
    print(df[["variable", "category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
