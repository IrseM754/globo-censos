"""Extract the place-of-birth and ethnicity tables of the Jersey Census 2021 parish profiles.

Input: the 12 parish profile PDFs downloaded by `download_statsjersey_census2021.py`.
Output: `data/raw/jersey/statsjersey_census2021/parish_tables.csv` with columns
`parish, table, group, category, value, note` (2021 persons), categories exactly as printed in the profiles
(`group` = the "White" heading of Table 2.2; `note` = the footnote of a merged row).

Text is extracted with `pdftotext -raw` (xpdf-tools, shipped with Git for Windows as /mingw64/bin/pdftotext, as in
`transform_belstat_belarus.py`). In raw mode each table row is one line:

- Table 2.1: "<label> <2021 persons> <change 2011-2021> <parish %> <Jersey %>", ending with a "Total" row;
- Table 2.2: "<label> <2011> <2021> <change> <parish %> <Jersey %>" ("Portuguese / Madeiran" is split over two lines
  before its figures; the "White" group heading is a line of its own). No total row: the 2021 column must add up
  to the Table 2.1 total.

Ethnicity rows differ by parish (small parishes merge groups): the full list is White (Jersey, British, Irish,
French, Polish, Portuguese / Madeiran, Other), Asian, Black, Mixed; St John, St Lawrence, St Mary, St Ouen and
Trinity print a second "Other" row (footnote "Includes Black, Asian and Mixed ethnicities") instead of
Asian/Black/Mixed, and St Mary has no French row. Rows are kept as printed.

Checks: the expected place-of-birth categories in order, known ethnicity labels, no duplicate rows, and both tables
adding up exactly to the parish total. Geometry for the parishes is pending (QUESTIONS.md Q44), so nothing is
written to `data/processed/` yet.

Usage: python parse_statsjersey_census2021.py
"""
from __future__ import annotations

import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from download_statsjersey_census2021 import OUT_DIR, PARISHES, pdf_name  # noqa: E402

OUT_CSV = OUT_DIR / "parish_tables.csv"
POB = ["Jersey", "British Isles", "Portugal / Madeira", "Poland", "Ireland (Republic)", "France",
       "Other European country", "Elsewhere in the world"]
ETHNICITY_LABELS = {"Jersey", "British", "Irish", "French", "Polish", "Portuguese / Madeiran", "Other", "Asian",
                    "Black", "Mixed"}
NUM = r"[+-]?[\d,]+(?:\.\d+)?\**"  # "*"/"**" mark footnotes on some change figures
PCT = r"(?:<\s?)?[\d.]+|-"


def pdftotext_raw(pdf: Path) -> list[str]:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True)
    return [ln.strip() for ln in res.stdout.decode("utf-8").splitlines()]


def to_int(s: str) -> int:
    return int(s.replace(",", "").replace("+", "").rstrip("*"))


def block(lines: list[str], start_rx: str, stop_rx: str) -> tuple[list[str], str]:
    starts = [i for i, ln in enumerate(lines) if re.match(start_rx, ln)]
    if len(starts) != 1:
        raise ValueError(f"{start_rx!r}: {len(starts)} matches")
    out = []
    for ln in lines[starts[0] + 1:]:
        if re.match(stop_rx, ln):
            return out, ln
        out.append(ln)
    raise ValueError(f"{start_rx!r}: no end ({stop_rx!r})")


def parse_pob(lines: list[str]) -> tuple[dict[str, int], int]:
    rows, total_line = block(lines, r"^Table 2\.1: .*place of birth", r"^Total ")
    rx = re.compile(rf"^(.+?) ({NUM}) ({NUM}) ({PCT}) ({PCT})$")
    values = {}
    for ln in rows:
        m = rx.match(ln)
        if m and m.group(1) in POB:
            values[m.group(1)] = to_int(m.group(2))
    if list(values) != POB:
        raise ValueError(f"place of birth categories {list(values)}")
    m = re.match(rf"^Total ({NUM}) ({NUM}) 100 100$", total_line)
    if not m:
        raise ValueError(f"place of birth total line {total_line!r}")
    return values, to_int(m.group(1))


def parse_ethnicity(lines: list[str]) -> list[tuple[str, str, int, str]]:
    """Rows (group, category, 2021 persons, note) of Table 2.2, in printed order."""
    rows, _ = block(lines, r"^Table 2\.2: Ethnicity of ", r"^Residential / employment status")
    rx = re.compile(rf"^(.*?) ?({NUM}) ({NUM}) ({NUM}) ({PCT}) ({PCT})$")
    notes = {}
    for ln in rows:
        m = re.match(r"^(\*+)\s*(Includes .+)$", ln)
        if m:
            notes[m.group(1)] = m.group(2).strip()
    out, pending, in_white = [], [], False
    for ln in rows:
        if ln == "White":
            in_white, pending = True, []
            continue
        m = rx.match(ln)
        if not m:
            pending.append(ln)
            continue
        # A label printed on its own lines ("Portuguese" + "/ Madeiran") precedes a row of bare figures.
        raw = m.group(1).strip() or " ".join(pending[-2:])
        pending = []
        stars = re.search(r"\*+$", raw)
        label = re.sub(r"\s*/\s*", " / ", raw[:stars.start()] if stars else raw).strip()
        if label not in ETHNICITY_LABELS:
            raise ValueError(f"ethnicity row {ln!r}")
        note = notes[stars.group(0)] if stars else ""
        out.append(("White" if in_white else "", label, to_int(m.group(3)), note))
        if in_white and label == "Other":
            in_white = False
    if not out or out[0][:2] != ("White", "Jersey"):
        raise ValueError(f"ethnicity rows {out}")
    keys = [(g, c) for g, c, _, _ in out]
    if len(set(keys)) != len(keys):
        raise ValueError(f"duplicate ethnicity rows {keys}")
    return out


def parse_profile(pdf: Path) -> tuple[dict[str, int], list[tuple[str, str, int, str]], int]:
    lines = pdftotext_raw(pdf)
    pob, total = parse_pob(lines)
    eth = parse_ethnicity(lines)
    if sum(pob.values()) != total:
        raise ValueError(f"{pdf.name}: place of birth adds to {sum(pob.values())}, total {total}")
    eth_sum = sum(v for _, _, v, _ in eth)
    if eth_sum != total:
        raise ValueError(f"{pdf.name}: ethnicity adds to {eth_sum}, total {total}")
    return pob, eth, total


def main() -> int:
    out_rows = []
    grand = 0
    for parish in PARISHES:
        pob, eth, total = parse_profile(OUT_DIR / pdf_name(parish))
        grand += total
        out_rows += [(parish, "place_of_birth", "", c, v, "") for c, v in pob.items()]
        out_rows += [(parish, "ethnicity", g, c, v, n) for g, c, v, n in eth]
        print(f"{parish}: {total} ({len(eth)} ethnicity rows)")
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["parish", "table", "group", "category", "value", "note"])
        w.writerows(out_rows)
    print("Jersey:", grand, "->", OUT_CSV)
    return 0


if __name__ == "__main__":
    sys.exit(main())
