r"""Moldova, population by main nationalities at the census of 1989 as republished by BNS in the Statistical
Yearbook 2017 (download_bns_moldova_census1989_timeline.py) -> common format: what Moldova could show at the first
position of the timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/moldova/bns_census1989_timeline/2_AS_2017.pdf (text layer, xpdf `pdftotext -layout`)
Writes  <out-dir>/moldova_bns_census1989_timeline_country.csv and the .labels_en.json sidecar, ONLY with
        --whole-republic (see "Geography"); without it the table is parsed, checked and printed, nothing is written.

Table 2.1.8 "Populația pe principalele naționalități (conform datelor recensămintelor populaţiei)", block
"Persoane / Persons", column 1989 -> culture/ethnicity. The page is found by its title; the header must be the six
censuses 1959, 1970, 1979, 1989, 2004, 2014 (the first four with footnote mark 1). The numbers are printed with a
space as thousands separator and the 2004/2014 columns are displaced in the text layer, so every row is read as
"the first four numbers" in every way the digits allow, and the reading is accepted only if it is the single one
in which each of the four columns 1959-1989 adds up exactly to its "Total populație" (nothing is typed by hand).
The row "Nedeclarată" is "…" (not available) in those censuses and is not written.
`category` = the Romanian row label as printed; English label = the label already reviewed for the same Romanian
name in moldova/bns_census2004_timeline (config/categories.yaml; s/t with cedilla or comma below treated alike),
else the English label printed in the yearbook.

Geography: footnote 1 of the table says the 1959-1989 figures are "presented in total for the country", i.e. the
whole republic of 1989, including Bender and the Left Bank of the Dniester. The map's country level (MDADM2024)
has three units: MD (the territory enumerated in 2004-2024), MD-BD (Bender) and MD-SN (Left Bank). The published
figure is the three together and none of them alone, and nothing may be split or subtracted, so by default the
transform writes nothing. --whole-republic writes the same published partition on the three units (the whole
republic shown as one colour), which needs the user's approval first (proposed in QUESTIONS.md).
"""
from __future__ import annotations

import argparse
import itertools
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "moldova/bns_census1989_timeline"
STEM = "moldova_bns_census1989_timeline_country"
PDF = schema.RAW_DIR / "moldova" / "bns_census1989_timeline" / "2_AS_2017.pdf"
YEAR = 1989
TITLE = "2.1.8. Populația pe principalele naționalități (conform datelor recensămintelor populaţiei)"
HEADER = re.compile(r"^\s*1959(\d)\s+1970\1\s+1979\1\s+1989\1\s+2004\s+2014(\d)\s*$")
FOOTNOTE = "Datele sunt prezentate în ansamblu pe ţară"
BLOCK_START, BLOCK_END = "Persoane /", "În % faţă de total"
TOTAL_LABEL = "Total populaţie"
NOT_AVAILABLE = "…"
CENSUSES = [1959, 1970, 1979, 1989]
WHOLE_REPUBLIC = ["MD", "MD-BD", "MD-SN"]      # the three country-level units of MDADM2024 together
REVIEWED_SOURCE = "moldova/bns_census2004_timeline"
FOLD = str.maketrans("ŞşŢţ", "ȘșȚț")


def pdf_pages() -> list[str]:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-layout", "-enc", "UTF-8", str(PDF), "-"], capture_output=True, check=True)
    return res.stdout.decode("utf-8").split("\f")


def readings(chunk: list[str]) -> list[list[int]]:
    """Every way of reading a run of digit groups as numbers: a number = a group of 1-3 digits followed by groups
    of exactly 3 digits."""
    if not chunk:
        return [[]]
    out = []
    for n in range(1, len(chunk) + 1):
        head = chunk[:n]
        if len(head[0]) > 3 or (head[0].startswith("0") and head != ["0"]) or any(len(g) != 3 for g in head[1:]):
            break
        out += [[int("".join(head))] + rest for rest in readings(chunk[n:])]
    return out


def first_four(tail: str) -> list[tuple[int, ...]]:
    """Candidate values of the first four columns of a row: its number runs (separated by 2+ spaces) are read
    from the left, whole runs at a time, until exactly four numbers are taken."""
    chunks = [c.split() for c in re.split(r"\s{2,}", tail.strip())]
    found = set()
    for k in range(1, len(chunks) + 1):
        for combo in itertools.product(*(readings(c) for c in chunks[:k])):
            nums = [n for part in combo for n in part]
            if len(nums) == len(CENSUSES):
                found.add(tuple(nums))
    return sorted(found)


def read_table() -> tuple[dict[int, int], dict[str, dict[int, int]], dict[str, str]]:
    """({census: total}, {Romanian label: {census: persons}}, {Romanian label: English label as printed})."""
    pages = [p for p in pdf_pages() if TITLE in p and BLOCK_START in p]
    if len(pages) != 1:
        raise ValueError(f"table 2.1.8 found on {len(pages)} pages")
    lines = pages[0].splitlines()
    header = [m for m in map(HEADER.match, lines) if m]
    if len(header) != 1:
        raise ValueError("header of the six censuses not found")
    if not any(re.match(rf"^\s*{header[0].group(1)}\s+{re.escape(FOOTNOTE)}", ln) for ln in lines):
        raise ValueError("footnote 1 (whole country) not found")
    start = next(i for i, ln in enumerate(lines) if ln.strip().startswith(BLOCK_START))
    end = next(i for i, ln in enumerate(lines) if ln.strip().startswith(BLOCK_END))
    block = lines[start + 1:end]
    rows: list[tuple[str, str, list[tuple[int, ...]]]] = []
    for i, ln in enumerate(block):
        m = re.match(r"^(\S.*?[^\d\s…])\s+([\d ]+|(?:…\s*)+)$", ln)
        if not m:
            continue
        label, tail = m.group(1).strip(), m.group(2)
        not_available = tail.strip().startswith(NOT_AVAILABLE)
        candidates = [] if not_available else first_four(tail)
        if not candidates:      # "…" row, or a name line that only carries displaced 2004/2014 numbers
            continue
        if " / " in label:
            ro, _, en = (p.strip() for p in label.split(" / "))
        else:       # the Russian and English names are the next two lines (which may carry displaced numbers)
            ro = label
            ru, en = (re.sub(r"[\d\s]+$", "", x).strip() for x in (block + ["", ""])[i + 1:i + 3])
            if not re.search("[А-Яа-я]", ru) or not re.fullmatch("[A-Za-z ,]+", en):
                continue        # not a row label (e.g. the English name line of the previous row)
        rows.append((ro, en, candidates))
    if not rows or rows[0][0].translate(FOLD) != TOTAL_LABEL.translate(FOLD) or len({r[0] for r in rows}) != len(rows):
        raise ValueError(f"unexpected rows: {[r[0] for r in rows]}")
    totals = rows[0][2]
    if len(totals) != 1:
        raise ValueError(f"total row read in {len(totals)} ways")
    good = [combo for combo in itertools.product(*(r[2] for r in rows[1:]))
            if all(sum(v[j] for v in combo) == totals[0][j] for j in range(len(CENSUSES)))]
    if len(good) != 1:
        raise ValueError(f"{len(good)} readings of the table add up to the published totals")
    values = {ro: dict(zip(CENSUSES, v)) for (ro, _, _), v in zip(rows[1:], good[0])}
    return dict(zip(CENSUSES, totals[0])), values, {ro: en for ro, en, _ in rows[1:]}


def english(printed: dict[str, str]) -> dict[str, str]:
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8")) or {}
    reviewed = {e["original"].translate(FOLD): e["en"]
                for e in cats.get(REVIEWED_SOURCE, {}).get("ethnicity", []) if e.get("status") == "ok"}
    return {ro: reviewed.get(ro.translate(FOLD), en) for ro, en in printed.items()}


def transform(regions: list[str] | None = None) -> tuple[pd.DataFrame, dict]:
    totals, values, printed = read_table()
    parts = tl.Partitions(SOURCE_ID)
    for rid in regions or []:
        parts.add(rid, "NUTS0", "MDADM2024", YEAR, "culture", "ethnicity", totals[YEAR],
                  {ro: v[YEAR] for ro, v in values.items()}, where="table 2.1.8")
    df = parts.frame() if regions else schema.coerce(pd.DataFrame(columns=schema.COLUMNS))
    return df, {"ethnicity": english(printed)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--whole-republic", action="store_true",
                    help="write the published whole-republic figure on MD, MD-BD and MD-SN (approved by the user on 2026-12-03, QUESTIONS.md Q131.1 = B)")
    args = ap.parse_args(argv)
    totals, values, printed = read_table()
    print("total", totals[YEAR], {ro: v[YEAR] for ro, v in values.items()})
    if not args.whole_republic:
        print("nothing written: the 1989 figure covers the whole republic (see the docstring); pass --whole-republic")
        return 0
    df, labels = transform(WHOLE_REPUBLIC)
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
