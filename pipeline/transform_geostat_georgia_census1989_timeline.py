r"""Georgia, population by ethnicity at the census of 1989 as republished by Geostat in the Statistical Yearbook
2018 (download_geostat_georgia_census1989_timeline.py) -> common format: what Georgia could show at the first
position of the timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/georgia/geostat_census1989_timeline/Yearbook_2018.pdf (text layer, xpdf `pdftotext -layout`)
Writes  <out-dir>/georgia_geostat_census1989_timeline_country.csv and the .labels_en.json sidecar, ONLY with
        --whole-republic (see "Pending decisions"); without it the table is parsed, checked and printed.

Table 2.4 "POPULATION BY ETHNICITY (Population census data)": columns 1989, 2002, 2014 in thousands and the same
three in per cent. In the text layer the numbers are displaced with respect to the row names, so the names (one
Georgian and one English line per row) and the numbers are read as two ordered lists: every number is assigned to
its column by its position under the header, the 1989 thousands and the 1989 percentages must both have exactly
one value per row, the groups must add up exactly to "Total population" and every published percentage must equal
its group's share of the total rounded to one decimal (which fixes the pairing of names and numbers; nothing is
typed by hand). `category` = the Georgian row name decoded from the AcadNusx font encoding; English label = the
English row name as printed. Footnote 3: the 1989 figure of "Yezidis" covers Yezidis and Kurds.

Pending decisions (QUESTIONS.md), which is why nothing is written by default:
  1. Territory: the 1989 census covered the whole republic; footnote 2 says only the 2002 and 2014 columns leave
     out Abkhazia and the Tskhinvali region. The map's country level (GEADM2024) has GE (the territory of the later
     censuses), GE12 (Abkhazia) and GE48 (Tskhinvali region): the published figure is the three together and none
     of them alone. --whole-republic writes the same partition on the three units.
  2. Unit: the table is in thousands with one decimal. --whole-republic writes value = thousands x 1000 (a unit
     conversion of the published figure, exact to the hundred persons published).
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
from transform_geostat_georgia_census2002_timeline import decode  # noqa: E402  (AcadNusx -> Georgian)

SOURCE_ID = "georgia/geostat_census1989_timeline"
STEM = "georgia_geostat_census1989_timeline_country"
PDF = schema.RAW_DIR / "georgia" / "geostat_census1989_timeline" / "Yearbook_2018.pdf"
YEAR = 1989
TITLE = "POPULATION BY ETHNICITY"
SUBTITLE = "(Population census data)"
HEADER = re.compile(r"^\s*(1989)\s+(2002)2\)\s+(2014)2\)\s+(1989)\s+(2002)\s+(2014)\s*$")
FOOTNOTE_TERRITORY = "Do not cover occupied territories of Georgia"
FOOTNOTE_YEZIDIS = "Covers Yezidis and Kurds"
TOTAL_EN = "Total population"
NUMBER = re.compile(r"(?<![\d.])(\d{1,3}(?: \d{3})*\.\d)(\d\))?(?![\d.])")
WHOLE_REPUBLIC = ["GE", "GE12", "GE48"]        # the three country-level units of GEADM2024 together


def pdf_pages() -> list[str]:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-layout", "-enc", "UTF-8", str(PDF), "-"], capture_output=True, check=True)
    return res.stdout.decode("utf-8").split("\f")


def read_table() -> tuple[int, dict[str, int], dict[str, str]]:
    """(total, {Georgian name: value}, {Georgian name: English name}) of the 1989 column, in tenths of a
    thousand persons (the printed precision)."""
    pages = [p for p in pdf_pages() if TITLE in p and SUBTITLE in p and FOOTNOTE_TERRITORY in p]
    if len(pages) != 1:
        raise ValueError(f"table 2.4 found on {len(pages)} pages")
    if FOOTNOTE_YEZIDIS not in pages[0]:
        raise ValueError("footnote 3 not found")
    lines = pages[0].splitlines()
    (h,) = [i for i, ln in enumerate(lines) if HEADER.match(ln)]
    m = HEADER.match(lines[h])
    ends = [m.end(i) for i in range(1, 7)]                 # right edge of each column header
    end = next(i for i in range(h, len(lines)) if re.match(r"^\s*1\)", lines[i]))
    names: list[str] = []
    columns: list[list[tuple[int, str | None]]] = [[] for _ in ends]
    for ln in lines[h + 1:end]:
        text = NUMBER.sub(lambda x: " " * len(x.group(0)), ln).strip()
        if text:
            if re.search(r"\d", text):
                raise ValueError(f"unread digits in {ln!r}")
            names.append(text)
        for x in NUMBER.finditer(ln):
            col = min(range(len(ends)), key=lambda i: abs(ends[i] - x.end(1)))
            columns[col].append((int(x.group(1).replace(" ", "").replace(".", "")), x.group(2)))
    if len(names) % 2:
        raise ValueError(f"row names are not Georgian/English pairs: {names}")
    ka, en = [decode(n) for n in names[0::2]], names[1::2]
    if en[0] != TOTAL_EN or not all(re.fullmatch("[A-Za-z ]+", e) for e in en) or len(set(ka)) != len(ka):
        raise ValueError(f"unexpected row names: {en}")
    thousands, percents = columns[0], columns[3]
    if len(thousands) != len(en) or len(percents) != len(en):
        raise ValueError(f"{len(en)} rows, {len(thousands)} values and {len(percents)} percentages for 1989")
    total = thousands[0][0]
    if sum(v for v, _ in thousands[1:]) != total:
        raise ValueError("the groups do not add up to the total")
    for name, (v, _), (p, _) in zip(en, thousands, percents):
        if round(1000 * v / total) != p:
            raise ValueError(f"{name}: {v} of {total} is not the published {p / 10} %")
    marked = [e for e, (_, mark) in zip(en, thousands) if mark]
    if marked != ["Yezidis"] or dict(zip(en, thousands))["Yezidis"][1] != "3)":
        raise ValueError(f"footnote marks on {marked}")
    return total, {k: v for k, (v, _) in zip(ka[1:], thousands[1:])}, dict(zip(ka[1:], en[1:]))


def transform(regions: list[str] | None = None) -> tuple[pd.DataFrame, dict]:
    total, values, labels = read_table()
    parts = tl.Partitions(SOURCE_ID)
    for rid in regions or []:       # tenths of a thousand -> persons
        parts.add(rid, "NUTS0", "GEADM2024", YEAR, "culture", "ethnicity", total * 100,
                  {k: v * 100 for k, v in values.items()}, where="table 2.4")
    df = parts.frame() if regions else schema.coerce(pd.DataFrame(columns=schema.COLUMNS))
    return df, {"ethnicity": labels}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--whole-republic", action="store_true",
                    help="write the published whole-republic figure on GE, GE12 and GE48 (approved by the user on 2026-12-03, QUESTIONS.md Q131.1 = B)")
    args = ap.parse_args(argv)
    total, values, labels = read_table()
    print("total (thousands)", total / 10, {labels[k]: v / 10 for k, v in values.items()})
    if not args.whole_republic:
        print("nothing written: territory and unit of the 1989 figure are pending (see the docstring)")
        return 0
    df, labels = transform(WHOLE_REPUBLIC)
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
