"""Jersey Census 2021 (Statistics Jersey), Island-wide tables of the final report -> common format.

File: see data/raw/jersey/statsjersey_census2021_report/SOURCE.md (report PDF, not versioned;
pipeline/download_statsjersey_census2021_report.py).

Jersey is drawn as one unit with the Island tables of the census report (QUESTIONS.md Q44 = C: the parish tables are
not summed and no ethnic rows are merged). Modes (rule 3: categories as published, nothing estimated):
  - culture/country_of_birth   Table 3.1 "Jersey's population by place of birth": Jersey, British Isles, Portugal /
                               Madeira, Poland, Ireland (Republic), France, Other European country, Elsewhere in the
                               world (the "Persons" column)
  - culture/ethnicity          Table 3.4 "Ethnicity of Jersey residents, 2021 and 2011", 2021 column: each row under
                               its group heading (White, Asian, Black, Mixed), written "<group>: <row>" as in the parish
                               profiles (e.g. "White: Jersey", "Asian: Other"); the footnote marks "*" and "**" of
                               Romanian, South African and Mixed "Other" are dropped from the names and their notes go
                               to the source note (Mixed: Other includes "Mixed - Asian and Black", about 10 people).

The census did not ask religion, language or nationality. Text comes from `pdftotext -raw` (xpdf-tools shipped with
Git for Windows), one page at a time; each table must add up to its published total (103,267), and both tables give
the same population. Labels are already English.

Writes data/processed/jersey_statsjersey_census2021.csv.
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
from transform_boundaries_jersey_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

RAW = schema.RAW_DIR / "jersey" / "statsjersey_census2021_report" / "R_CensusFinalReport_20221213_SJ.pdf"
OUT = schema.PROCESSED_DIR / "jersey_statsjersey_census2021.csv"
SOURCE_ID = "jersey/statsjersey_census2021_report"
YEAR = 2021
PAGES = range(15, 31)

T31 = "Table 3.1: Jersey's population by place of birth"
T34 = "Table 3.4: Ethnicity of Jersey residents, 2021 and 2011"
BIRTHPLACES = ["Jersey", "British Isles", "Portugal / Madeira", "Poland", "Ireland (Republic)", "France",
               "Other European country", "Elsewhere in the world"]
ETHNIC_GROUPS = ["White", "Asian", "Black", "Mixed"]

NUM = r"\d{1,3}(?:,\d{3})*"


def pdftotext(pdf: Path, page: int) -> list[str]:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", "-f", str(page), "-l", str(page), str(pdf), "-"],
                         capture_output=True, check=True)
    return [ln.strip() for ln in res.stdout.decode("utf-8").splitlines()]


def to_int(s: str) -> int:
    return int(s.replace(",", ""))


def table_lines(pdf: Path, title: str) -> list[str]:
    for p in PAGES:
        lines = [ln.replace("’", "'") for ln in pdftotext(pdf, p)]   # typographic apostrophe
        if title in lines:
            return lines[lines.index(title) + 1:]
    raise ValueError(f"{title!r} not found on pages {PAGES.start}-{PAGES.stop - 1}")


def place_of_birth(pdf: Path) -> tuple[dict[str, int], int]:
    lines = table_lines(pdf, T31)
    out, total = {}, None
    rx = re.compile(rf"(?P<label>.+?) (?P<n>{NUM}) \d+(?: .*)?")
    for line in lines:
        m = rx.fullmatch(line)
        if not m:
            continue
        label = m.group("label")
        if label == "Total":
            total = to_int(m.group("n"))
            break
        if label in BIRTHPLACES and label not in out:
            out[label] = to_int(m.group("n"))
    if list(out) != BIRTHPLACES or total is None or sum(out.values()) != total:
        raise ValueError(f"Table 3.1 does not match: {out}, total {total}")
    return out, total


def ethnicity(pdf: Path) -> dict[str, int]:
    lines = table_lines(pdf, T34)
    rx = re.compile(rf"(?P<label>[A-Za-z][A-Za-z /]*?)(?P<mark>\**) (?P<n>{NUM}) (?P<pct>\d+\.\d)(?: .*)?")
    out, group = {}, None
    for line in lines:
        if line.startswith("*"):   # footnotes: end of the table
            break
        if line in ETHNIC_GROUPS:
            group = line
            continue
        m = rx.fullmatch(line)
        if not m:
            continue
        if group is None:
            raise ValueError(f"Table 3.4: row before any group heading: {line!r}")
        name = f"{group}: {m.group('label').strip()}"
        if name in out:
            raise ValueError(f"Table 3.4: repeated row {name!r}")
        out[name] = to_int(m.group("n"))
    if {n.split(":")[0] for n in out} != set(ETHNIC_GROUPS):
        raise ValueError(f"Table 3.4: groups found {sorted(out)}")
    return out


def transform(pdf: Path = RAW) -> pd.DataFrame:
    pob, total = place_of_birth(pdf)
    eth = ethnicity(pdf)
    if sum(eth.values()) != total:
        raise ValueError(f"Table 3.4 adds up to {sum(eth.values())}, not the population {total}")
    rows = []
    for variable, cats in (("country_of_birth", pob), ("ethnicity", eth)):
        for cat, value in cats.items():
            if value <= 0:
                raise ValueError(f"{variable}: empty category {cat!r}")
            rows.append(dict(region_id=REGION_ID, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR,
                             layer="culture", variable=variable, category=cat, value=value, share=value / total,
                             source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    if not RAW.is_file():
        print(f"Missing {RAW}; run pipeline/download_statsjersey_census2021_report.py first")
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
