"""2001 Guernsey Census Report (States of Guernsey) -> common format, first step of the timeline (QUESTIONS.md Q125).

Reads   data/raw/guernsey/census2001_timeline/guernsey_census_report_2001.pdf (download_gov_guernsey_census2001_timeline.py)
Writes  <out-dir>/guernsey_census2001_timeline.csv and the .labels_en.json sidecar; <out-dir> = data/processed.

  culture/country_of_birth   Appendix 3, Table 4 "Year of Last Taking up Residence by Birth", Total column:
                             Guernsey, Alderney, Sark, Jersey, UK, Republic Of Ireland, Portugal, Other EU,
                             Other Europe, Other (as printed). Island of Guernsey (region GG-GSY), 59,807 persons.

Text comes from `pdftotext -raw -enc UTF-8` (xpdf, shipped with Git for Windows). On the page of Table 4 the raw text
prints the eleven figure rows first (countries in table order, then Total; empty cells are left out, so rows have
different lengths) and the row labels after them. Checks: the labels appear once each, in this order; every row's
last figure (Total column) equals the sum of its other figures; the Total row has all 16 columns; the ten countries
add up exactly to its Total. (Columns cannot be checked: empty cells are dropped from the raw rows, so the year
groups of a country row are not aligned; only the Total column is used.)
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
from transform_boundaries_guernsey_islands import ALDERNEY, BOUNDARY_VERSION, GUERNSEY, LEVEL, SARK  # noqa: E402

SOURCE_ID = "guernsey/census2001_timeline"
PDF = schema.RAW_DIR / "guernsey" / "census2001_timeline" / "guernsey_census_report_2001.pdf"
STEM = "guernsey_census2001_timeline"
YEAR = 2001
TITLE = "Year of Last Taking up Residence by Birth"
COUNTRIES = ["Guernsey", "Alderney", "Sark", "Jersey", "UK", "Republic Of Ireland", "Portugal", "Other EU",
             "Other Europe", "Other"]
N_COLUMNS = 16  # Up to 1975, 1976-80, 1981-85, 1986-90, 1991 ... 2001, Total
LABELS_EN = {"country_of_birth": {"Republic Of Ireland": "Republic of Ireland"}}


def have_raw() -> bool:
    return PDF.is_file()


def table_page(pdf: Path) -> list[str]:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True)
    pages = [p for p in res.stdout.decode("utf-8").split("\f") if "Table: 4" in p and TITLE in p]
    if len(pages) != 1:
        raise ValueError(f"expected one page with Table 4, found {len(pages)}")
    return [" ".join(ln.split()) for ln in pages[0].splitlines()]


def parse(lines: list[str]) -> tuple[dict[str, int], int]:
    # the figure rows sit between the "Count" line and the first row label (the year headers come later)
    start, end = lines.index("Count") + 1, lines.index(COUNTRIES[0])
    figures = lines[start:end]
    if not all(re.fullmatch(r"\d+(?: \d+)*", ln) for ln in figures):
        raise ValueError(f"unexpected text among the figure rows: {figures}")
    rows = [[int(x) for x in ln.split()] for ln in figures]
    if len(rows) != len(COUNTRIES) + 1:
        raise ValueError(f"expected {len(COUNTRIES) + 1} figure rows, found {len(rows)}")
    labels = [ln for ln in lines if ln in COUNTRIES]
    if labels != COUNTRIES:
        raise ValueError(f"row labels not as expected: {labels}")
    for r in rows:
        if len(r) > N_COLUMNS or sum(r[:-1]) != r[-1]:
            raise ValueError(f"row does not add up to its Total: {r}")
    if len(rows[-1]) != N_COLUMNS:
        raise ValueError(f"Total row has {len(rows[-1])} figures, expected {N_COLUMNS}")
    out = {c: r[-1] for c, r in zip(COUNTRIES, rows[:-1])}
    total = rows[-1][-1]
    if sum(out.values()) != total:
        raise ValueError(f"countries add up to {sum(out.values())}, Total {total}")
    return out, total


def transform() -> tuple[pd.DataFrame, dict]:
    items, total = parse(table_page(PDF))
    rows = [dict(region_id=GUERNSEY, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR, layer="culture",
                 variable="country_of_birth", category=c, value=v, share=v / total, source_id=SOURCE_ID)
            for c, v in items.items() if v]
    # Alderney and Sark had their own 2001 reports; their tables are not machine-readable: marked "no data"
    rows += [dict(region_id=rid, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR, layer="culture",
                  variable="country_of_birth", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                  source_id=SOURCE_ID) for rid in (ALDERNEY, SARK)]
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
    print(df[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
