"""2021 Isle of Man Census (Statistics Isle of Man, Cabinet Office) -> common format.

File: see data/raw/isle_of_man/census2021/SOURCE.md ("2021 Isle of Man Census Report part 1", PDF saved by hand
because gov.im rejects scripted downloads; not versioned until its licence is verified; SHA-256 checked here).

The report publishes our variables only for the whole island (the one table by area, Table 2.13, is Manx language
ability, not one of our variables), so the Isle of Man is drawn as one unit, as Gibraltar, Jersey and Guernsey
(QUESTIONS.md Q43-Q45). Modes (rule 3: categories exactly as published, nothing estimated or aggregated):
  - culture/country_of_birth      Table 2.6  "Resident Population by Place of Birth": the 25 sub-regions (Isle of
                                  Man, United Kingdom, Republic of Ireland, Channel Islands, then UN geoscheme
                                  regions; "Northern Europe" excludes the UK, Ireland, the Isle of Man and the
                                  Channel Islands, per footnote 7). Adds up to the resident population, 84,069.
  - culture/citizenship_country   Table 2.7  "Resident Population by Nationality": the 25 sub-regions (Manx, British,
                                  Irish, then UN geoscheme groups) plus "Data not available" = 212 people, the figure
                                  of footnote 8 (published, not derived). Adds up to 84,069.
  - culture/ethnicity             Table 2.10 "Resident Population by Ethnicity": the detailed ethnic-group rows (the
                                  five headings are subtotals and are left out). The table repeats the row label
                                  "Other Ethnic Group" under four headings; those rows are named
                                  "<heading>: Other Ethnic Group" so they stay distinct. Adds up to 84,069.
  - language/language_at_home     Table 2.11 "Language Mainly Spoken at Home" (census question 6, "What language do
                                  you use most in the home?") plus "Data unavailable" = 41 people (footnote 12).
                                  Adds up to 84,069. "Chinese" includes all Chinese languages (footnote 13).
  - religion/religion             Table 2.12 "Residents by Religious Faith and Age", Total column. The question was
                                  voluntary and the published total (74,487) is that of those who answered
                                  (footnote 14), so the shares are over those who answered; the non-respondents
                                  are not published as a row and are not derived. "Other" is published as 0 and is
                                  left out (a zero row cannot be drawn and adds nothing).

Text comes from `pdftotext -raw` (xpdf-tools shipped with Git for Windows), one page at a time. Every table is
checked before use: sub-regions add up to their published region totals (Tables 2.6, 2.7), detail rows add up to their
heading subtotals (Table 2.10), the religion rows add up to the published Total, and the whole-population tables add
up to 84,069.

All labels are already English (the census is published in English).

Writes data/processed/isle_of_man_census2021.csv.
"""
from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_isle_of_man_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

RAW = schema.RAW_DIR / "isle_of_man" / "census2021" / "2021-01-27-census-report-part-i-final-2.pdf"
RAW_SHA256 = "b47688130db7e44157f371719506f4267f9b38dd792dd68951807c64e98ba6c5"
OUT = schema.PROCESSED_DIR / "isle_of_man_census2021.csv"
SOURCE_ID = "isle_of_man/census2021"
YEAR = 2021
POPULATION = 84069   # resident population on census night (report, Table 2.6 total)

PAGE_BIRTH_NATIONALITY = 24   # Tables 2.6 and 2.7
PAGE_ETHNICITY = 27           # Table 2.10
PAGE_LANGUAGE_RELIGION = 28   # Tables 2.11 and 2.12

REGIONS = ["European", "African", "Americas", "Asian", "Oceanian"]
ETHNIC_HEADINGS = ["White", "Asian, Asian Manx, Asian British", "Black, Black Manx, Black British",
                   "Mixed or Multiple Ethnic Groups", "Other ethnic group"]
OTHER_ROW = "Other Ethnic Group"
NATIONALITY_NOT_AVAILABLE = ("Data not available", r"Data not available for ([\d,]+) people\.")
LANGUAGE_UNAVAILABLE = ("Data unavailable", r"Data unavailable for ([\d,]+) people\.")

NUM = r"\d{1,3}(?:,\d{3})*|\d+"
ROW = re.compile(rf"^(.*?[A-Za-z)]\d*)\s+({NUM})(?:\s+[\d.]+%)?$")   # label may end in a footnote marker


def pdftotext(pdf: Path, page: int) -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", "-f", str(page), "-l", str(page), str(pdf), "-"],
                         capture_output=True, check=True)
    return res.stdout.decode("utf-8")


def to_int(s: str) -> int:
    return int(s.replace(",", ""))


def section(text: str, start: str, end: str | None) -> list[str]:
    """Lines strictly between the line starting with `start` and the next line starting with `end`."""
    lines = [ln.strip() for ln in text.splitlines()]
    i = next(k for k, ln in enumerate(lines) if ln.startswith(start))
    out = []
    for ln in lines[i + 1:]:
        if end is not None and ln.startswith(end):
            break
        out.append(ln)
    return out


def footnote(text: str, pattern: str) -> int:
    m = re.search(pattern, text)
    if not m:
        raise ValueError(f"footnote not found: {pattern}")
    return to_int(m.group(1))


def by_region(lines: list[str], table: str) -> dict[str, int]:
    """Tables 2.6 / 2.7: region headings, sub-region rows, a 'Total' row per region (checked)."""
    cats: dict[str, int] = {}
    region, part = None, 0
    seen = []
    for ln in lines:
        if ln in REGIONS:
            region, part = ln, 0
            seen.append(ln)
            continue
        m = ROW.match(ln)
        if not m or region is None:
            continue
        label = re.sub(r"\d+$", "", m.group(1)).strip()   # footnote markers glued to the label ("Northern Europe7")
        value = to_int(m.group(2))
        if label == "Total":
            if value != part:
                raise ValueError(f"{table} {region}: rows add up to {part}, published total {value}")
            region = None
            continue
        if label in cats:
            raise ValueError(f"{table}: duplicate category {label!r}")
        cats[label] = value
        part += value
    if seen != REGIONS:
        raise ValueError(f"{table}: regions {seen}")
    return cats


def birth_and_nationality(pdf: Path) -> tuple[dict[str, int], dict[str, int]]:
    text = pdftotext(pdf, PAGE_BIRTH_NATIONALITY)
    birth = by_region(section(text, "Table 2.6:", "Table 2.7:"), "Table 2.6")
    nationality = by_region(section(text, "Table 2.7:", None), "Table 2.7")
    label, rx = NATIONALITY_NOT_AVAILABLE
    nationality[label] = footnote(text, rx)
    return birth, nationality


def ethnicity(pdf: Path) -> dict[str, int]:
    """Table 2.10: heading subtotals (checked, then dropped) and detail rows."""
    lines = section(pdftotext(pdf, PAGE_ETHNICITY), "Table 2.10:", None)
    cats: dict[str, int] = {}
    heading, subtotal, part = None, 0, 0
    seen = []

    def close() -> None:
        if heading is not None and part != subtotal:
            raise ValueError(f"Table 2.10 {heading}: rows add up to {part}, subtotal {subtotal}")

    for ln in lines:
        m = ROW.match(ln)
        if not m:
            continue
        label, value = m.group(1).strip(), to_int(m.group(2))
        if label in ETHNIC_HEADINGS:
            close()
            heading, subtotal, part = label, value, 0
            seen.append(label)
            if label == "Mixed or Multiple Ethnic Groups":   # published without detail rows
                cats[label] = value
                part = value
            continue
        if heading is None:
            continue
        name = f"{heading}: {OTHER_ROW}" if label == OTHER_ROW else label
        if name in cats:
            raise ValueError(f"Table 2.10: duplicate category {name!r}")
        cats[name] = value
        part += value
    close()
    if seen != ETHNIC_HEADINGS:
        raise ValueError(f"Table 2.10: headings {seen}")
    return cats


def language_and_religion(pdf: Path) -> tuple[dict[str, int], dict[str, int]]:
    text = pdftotext(pdf, PAGE_LANGUAGE_RELIGION)
    language: dict[str, int] = {}
    for ln in section(text, "Table 2.11:", "Table 2.12:"):
        m = ROW.match(ln)
        if m and not ln.startswith("Language "):
            language[re.sub(r"\d+$", "", m.group(1)).strip()] = to_int(m.group(2))   # "Chinese13"
    label, rx = LANGUAGE_UNAVAILABLE
    language[label] = footnote(text, rx)

    religion: dict[str, int] = {}
    total = None
    row = re.compile(rf"^([A-Za-z][A-Za-z ]*?)\s+((?:(?:{NUM})\s+){{18}}(?:{NUM}))$")   # Total + 18 age groups
    for ln in section(text, "Table 2.12:", None):
        m = row.match(ln)
        if not m:
            continue
        nums = [to_int(x) for x in m.group(2).split()]
        if sum(nums[1:]) != nums[0]:
            raise ValueError(f"Table 2.12 {m.group(1)}: age groups add up to {sum(nums[1:])}, total {nums[0]}")
        if m.group(1) == "Total":
            total = nums[0]
        else:
            religion[m.group(1)] = nums[0]
    if total is None or sum(religion.values()) != total:
        raise ValueError(f"Table 2.12: rows add up to {sum(religion.values())}, published total {total}")
    return language, religion


def check_raw(pdf: Path) -> None:
    sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if sha != RAW_SHA256:
        raise ValueError(f"{pdf.name}: SHA-256 {sha} differs from SOURCE.md; record the new version first")


def transform(pdf: Path = RAW) -> pd.DataFrame:
    check_raw(pdf)
    birth, nationality = birth_and_nationality(pdf)
    language, religion = language_and_religion(pdf)
    tables = {
        ("culture", "country_of_birth"): birth,
        ("culture", "citizenship_country"): nationality,
        ("culture", "ethnicity"): ethnicity(pdf),
        ("language", "language_at_home"): language,
        ("religion", "religion"): religion,
    }
    for (_, variable), cats in tables.items():
        if variable != "religion" and sum(cats.values()) != POPULATION:
            raise ValueError(f"{variable}: adds up to {sum(cats.values())}, not {POPULATION}")
    rows = []
    for (layer, variable), cats in tables.items():
        total = sum(cats.values())
        for cat, value in cats.items():
            if value == 0:   # Table 2.12 "Other" (0): nothing to draw
                continue
            rows.append(dict(region_id=REGION_ID, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR,
                             layer=layer, variable=variable, category=cat, value=value, share=value / total,
                             source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    if not RAW.is_file():
        print(f"Missing {RAW}; download it by hand (see its SOURCE.md)")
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
