"""Census of Gibraltar 2022 (HM Government of Gibraltar, Statistics Office) -> common format.

File: see data/raw/gibraltar/census2022/SOURCE.md (report PDF, not versioned; pipeline/download_gibraltar_census2022.py).

Gibraltar is drawn as one unit with the tables published for the whole territory (QUESTIONS.md Q43 = A: only the
tables that add up to their own totals). Modes (rule 3: categories exactly as published, nothing estimated):
  - culture/citizenship_country   Table 2  "Population by Age Group, Nationality Group and Sex" (Total row):
                                  Gibraltarian, Other British, Moroccan, Spanish, Other EU, Other (the census's own
                                  nationality groups; the detailed Table 23 does not extract reliably from the PDF)
  - culture/country_of_birth      Table 12 "Population by Age, Country of Birth and Sex" (Total row):
                                  Gibraltar, UK, Morocco, Spain, Other EU, Other
  - religion/religion             Table 40 "Population by Religion, Year of Arrival in Gibraltar and Sex" (Total column)
  - language/main_language        Table 51 "Population aged 14 years and over by Main Language, Nationality Group and
                                  Sex" (Total column): English, Spanish, Arabic, Other (population aged 14 and over;
                                  "Other" includes 4 users of British Sign Language, per the table note)

Text comes from `pdftotext -raw` (xpdf-tools shipped with Git for Windows, as for Jersey), one page at a time. Every
table is checked before it is used: T = M + F for each category, the categories add up to the published total, and
the three whole-population tables give the same total (37,936 usually-resident persons). Column labels of Tables 2
and 12 are checked against the `-layout` header of their page (the raw text scrambles the header).

All labels are already English (the census is published in English).

Writes data/processed/gibraltar_census2022.csv.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_gibraltar_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

RAW = schema.RAW_DIR / "gibraltar" / "census2022" / "Census_of_Gibraltar_2022_Report.pdf"
OUT = schema.PROCESSED_DIR / "gibraltar_census2022.csv"
SOURCE_ID = "gibraltar/census2022"
YEAR = 2022

NATIONALITY_GROUPS = ["Gibraltarian", "Other British", "Moroccan", "Spanish", "Other EU", "Other"]
BIRTH_COUNTRIES = ["Gibraltar", "UK", "Morocco", "Spain", "Other EU", "Other"]

# (title of the table, first page to look at, last page)
T2 = ("Table 2. Population by Age Group, Nationality Group and Sex", 95, 100)
T12 = ("Table 12. Population by Age, Country of Birth and Sex", 118, 123)
T40 = ("Table 40. Population by Religion, Year of Arrival in Gibraltar and Sex", 170, 174)
T51 = ("Table 51. Population aged 14 years and over by Main Language, Nationality Group", 189, 193)

NUM = r"(?:\d{1,3}(?:,\d{3})*|-)"


def pdftotext(pdf: Path, page: int, mode: str) -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, mode, "-enc", "UTF-8", "-f", str(page), "-l", str(page), str(pdf), "-"],
                         capture_output=True, check=True)
    return res.stdout.decode("utf-8")


def to_int(s: str) -> int:
    return 0 if s == "-" else int(s.replace(",", ""))


def find_pages(pdf: Path, spec: tuple[str, int, int]) -> list[int]:
    title, first, last = spec
    pages = [p for p in range(first, last + 1) if title in pdftotext(pdf, p, "-raw")]
    if not pages:
        raise ValueError(f"{title!r} not found on pages {first}-{last}")
    return pages


def check_header(pdf: Path, page: int, labels: list[str]) -> None:
    text = re.sub(r"\s+", " ", pdftotext(pdf, page, "-layout"))
    rx = r"\s+".join(re.escape(x) for x in labels + ["Total"])
    if not re.search(rx, text):
        raise ValueError(f"column labels {labels} not found in the header of page {page}")


def total_row(pdf: Path, pages: list[int], n: int) -> list[int]:
    """The 'Total <n numbers>' row of a table spread over `pages` (it appears once)."""
    rows = []
    for p in pages:
        for line in pdftotext(pdf, p, "-raw").splitlines():
            m = re.fullmatch(rf"Total((?: {NUM})+)", line.strip())
            if m and len(m.group(1).split()) == n:
                rows.append([to_int(x) for x in m.group(1).split()])
    if len(rows) != 1:
        raise ValueError(f"expected one Total row of {n} numbers on pages {pages}, found {len(rows)}")
    return rows[0]


def nationality(pdf: Path) -> dict[str, int]:
    pages = find_pages(pdf, T2)
    check_header(pdf, pages[0], NATIONALITY_GROUPS)
    row = total_row(pdf, pages, 3 * (len(NATIONALITY_GROUPS) + 1))
    triples = [row[i:i + 3] for i in range(0, len(row), 3)]
    if any(m + f != t for m, f, t in triples):
        raise ValueError(f"Table 2: T != M + F in {triples}")
    out = dict(zip(NATIONALITY_GROUPS, (t for _, _, t in triples[:-1])))
    if sum(out.values()) != triples[-1][2]:
        raise ValueError("Table 2: nationality groups do not add up to the total")
    return out


def country_of_birth(pdf: Path) -> dict[str, int]:
    pages = find_pages(pdf, T12)
    check_header(pdf, pages[0], BIRTH_COUNTRIES)
    row = total_row(pdf, pages, 2 * len(BIRTH_COUNTRIES) + 3)
    pairs, (tm, tf, tt) = [row[i:i + 2] for i in range(0, 2 * len(BIRTH_COUNTRIES), 2)], row[-3:]
    if sum(m for m, _ in pairs) != tm or sum(f for _, f in pairs) != tf or tm + tf != tt:
        raise ValueError(f"Table 12: totals do not add up: {row}")
    return {c: m + f for c, (m, f) in zip(BIRTH_COUNTRIES, pairs)}


def by_label(pdf: Path, spec: tuple[str, int, int], n_cols: int) -> dict[str, int]:
    """Tables laid out as 'Label n1 .. nk Total' / 'M ...' / 'F ...' rows; returns {label: Total column}.

    Checks every column (T = M + F), every row (columns add up to its Total) and the Total row (labels add up)."""
    pages = find_pages(pdf, spec)
    if len(pages) != 1:
        raise ValueError(f"{spec[0]!r} on several pages {pages}")
    lines = [ln.strip() for ln in pdftotext(pdf, pages[0], "-raw").splitlines()]
    rx = re.compile(rf"(?P<label>[A-Za-z][A-Za-z /]*?)((?: {NUM}){{{n_cols}}})")
    blocks: list[tuple[str, list[int], list[int], list[int]]] = []
    for i, line in enumerate(lines):
        m = rx.fullmatch(line)
        if not m or m.group("label") in ("M", "F") or i + 2 >= len(lines):
            continue
        mm, ff = rx.fullmatch(lines[i + 1]), rx.fullmatch(lines[i + 2])
        if not (mm and ff and mm.group("label") == "M" and ff.group("label") == "F"):
            raise ValueError(f"{spec[0]}: no M/F rows after {line!r}")
        vals = [[to_int(x) for x in g.group(2).split()] for g in (m, mm, ff)]
        blocks.append((m.group("label").strip(), *vals))
    for label, t, mv, fv in blocks:
        if any(a + b != c for a, b, c in zip(mv, fv, t)):
            raise ValueError(f"{spec[0]}: T != M + F for {label!r}")
        if sum(t[:-1]) != t[-1]:
            raise ValueError(f"{spec[0]}: row {label!r} does not add up to its Total")
    if not blocks or blocks[-1][0] != "Total":
        raise ValueError(f"{spec[0]}: no Total row")
    out = {label: t[-1] for label, t, _, _ in blocks[:-1]}
    if len(out) != len(blocks) - 1:
        raise ValueError(f"{spec[0]}: repeated labels")
    if sum(out.values()) != blocks[-1][1][-1]:
        raise ValueError(f"{spec[0]}: categories do not add up to the Total row")
    return out


def transform(pdf: Path = RAW) -> pd.DataFrame:
    tables = {
        ("culture", "citizenship_country"): nationality(pdf),
        ("culture", "country_of_birth"): country_of_birth(pdf),
        ("religion", "religion"): by_label(pdf, T40, 15),
        ("language", "main_language"): by_label(pdf, T51, 7),
    }
    population = {sum(v.values()) for k, v in tables.items() if k[1] != "main_language"}
    if len(population) != 1:
        raise ValueError(f"whole-population tables disagree: {population}")
    rows = []
    for (layer, variable), cats in tables.items():
        total = sum(cats.values())
        for cat, value in cats.items():
            if value <= 0:
                raise ValueError(f"{variable}: empty category {cat!r}")
            rows.append(dict(region_id=REGION_ID, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR,
                             layer=layer, variable=variable, category=cat, value=value, share=value / total,
                             source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    if not RAW.is_file():
        print(f"Missing {RAW}; run pipeline/download_gibraltar_census2022.py first")
        return 1
    df = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    for var, g in df.groupby("variable", sort=False):
        print(f"{var}: {len(g)} categories, total {int(g['value'].sum())}")
    print(f"Saved: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
