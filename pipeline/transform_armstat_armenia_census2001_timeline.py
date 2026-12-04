"""Armstat 2001 census, national tables 5.2, 6.2 and 6.3 (download_armstat_armenia_census2001_timeline.py) ->
common format: ethnicity, mother tongue, citizenship and place of birth of Armenia in 2001, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/armenia/armstat_census2001_timeline/{5.2.txt, 6.2.txt, 6.3.txt}   (pdftotext -raw of the PDFs)
Writes  <out-dir>/armenia_armstat_census2001_timeline.csv and the .labels_en.json sidecar

Country only ("AM", NUTS0, AMADM2024); de jure population 3 213 011.
  culture/ethnicity            table 5.2, first block (Republic of Armenia, urban and rural together): the column
                               "Total" of the rows Armenians, Yezed, Russians, Ukrainians, Other.
  language/mother_tongue       table 5.2, row "RA": the columns Armenian, Yezidian, Russian, Ukrainian, Other language.
  culture/citizenship_country  table 6.2, first block (both sexes, all durations of residence): Armenia, Georgia,
                               Iran, Russia, Ukraine, USA, Other, Without citizenship.
  culture/place_of_birth       table 6.3, first block (both sexes): "RA" (born in the Republic of Armenia; its eleven
                               marz rows are checked to add up to it and are not written: the table is national
                               and the 2011 and 2022 censuses publish the marz of birth by marz of residence) and
                               the 15 rows under "Foreign countries" (a subtotal, checked and not written).
`category` = the English label printed in the table (the tables are trilingual; the Armenian and Russian labels use
legacy fonts that do not survive the text extraction). English labels for display: ENGLISH where the printed one is
an abbreviation or an unusual spelling ("RA", "Yezed", "RNK"), otherwise the printed label.

Reading the text: every data row is one line "<Armenian label> <figures>" followed by a line with the English
label. Tables 5.2 and 6.3 print thousands separated by a space, so a row is a run of digit groups; it is cut into
its numbers with the row's own arithmetic (the first number equals the sum of the others: mother tongues or age
groups), and the row is rejected unless exactly one cut fits. Table 6.2 prints thousands with a comma.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "armenia/armstat_census2001_timeline"
STEM = "armenia_armstat_census2001_timeline"
RAW = schema.RAW_DIR / "armenia" / "armstat_census2001_timeline"
BV, LEVEL, COUNTRY = "AMADM2024", "NUTS0", "AM"
YEAR = 2001
POPULATION = 3213011
HOME = "RA"                                    # row of the whole republic (5.2, 6.2) / born in the republic (6.3)
ETHNICITIES = ["Armenians", "Yezed", "Russians", "Ukrainians", "Other"]
TONGUES = ["Armenian", "Yezidian", "Russian", "Ukrainian", "Other language"]
CITIZENSHIPS = ["Armenia", "Georgia", "Iran", "Russia", "Ukraine", "USA", "Other", "Without citizenship"]
MARZES = 11                                     # Yerevan and the ten marzes, between "RA" and "Foreign countries"
FOREIGN = "Foreign countries"
BIRTH_COUNTRIES = ["Azerbaijan", "Germany", "Turkey", "Turkmenistan", "Iran", "Lebanon", "RNK", "Greece",
                   "Kazakhstan", "Russia", "Syria", "Georgia", "Ukraine", "Uzbekistan", "Other"]
ENGLISH = {"Yezed": "Yezidi", "Armenians": "Armenian", "Russians": "Russian", "Ukrainians": "Ukrainian",
           "Yezidian": "Yezidi", "Without citizenship": "Stateless", HOME: "Armenia", "RNK": "Nagorno-Karabakh"}


def cuts(groups: list[str], k: int) -> list[list[int]]:
    """Every way of cutting digit groups ("3", "213", "011", ...) into k numbers written with a space as thousands
    separator (a number = a group of 1-3 digits without leading zero, unless it is "0", plus groups of 3 digits)."""
    if k == 0:
        return [[]] if not groups else []
    out = []
    for n in range(1, len(groups) - k + 2):
        head = groups[:n]
        if len(head[0]) > 3 or (head[0].startswith("0") and (n > 1 or head[0] != "0")) or any(
                len(g) != 3 for g in head[1:]):
            continue
        out += [[int("".join(head))] + rest for rest in cuts(groups[n:], k - 1)]
    return out


def spaced(groups: list[str], k: int, where: str) -> list[int]:
    """The k numbers of a row whose first number is the sum of the others; exactly one cut must fit."""
    fits = [c for c in cuts(groups, k) if c[0] == sum(c[1:])]
    if len(fits) != 1:
        raise ValueError(f"{where}: {len(fits)} ways of reading {' '.join(groups)}")
    return fits[0]


def data_rows(table: str, pattern: str) -> list[tuple[str, list[str]]]:
    """(English label, figure tokens) of every data row of a table's text, in printed order. A data row is a line
    ending in at least six tokens matching `pattern`; its label is "RA" when the line carries it, otherwise the
    next line."""
    lines = [" ".join(ln.split()) for ln in (RAW / f"{table}.txt").read_text(encoding="utf-8").splitlines()]
    rx = re.compile(pattern)
    out = []
    for i, ln in enumerate(lines):
        tokens = ln.split()
        n = 0
        while n < len(tokens) and rx.fullmatch(tokens[-1 - n]):
            n += 1
        if n < 6 or n == len(tokens):
            continue
        label = HOME if tokens[:len(tokens) - n][-2:-1] == [HOME] else lines[i + 1] if i + 1 < len(lines) else ""
        out.append((label, tokens[len(tokens) - n:]))
    return out


def ethnicity_and_tongue() -> tuple[dict[str, int], dict[str, int]]:
    rows = data_rows("5.2", r"\d{1,3}")[:1 + len(ETHNICITIES)]
    if [lab for lab, _ in rows] != [HOME, *ETHNICITIES]:
        raise ValueError(f"table 5.2: unexpected rows {[lab for lab, _ in rows]}")
    values = {lab: spaced(groups, 1 + len(TONGUES), f"table 5.2, {lab}") for lab, groups in rows}
    total = values[HOME]
    if total[0] != POPULATION or [sum(values[e][i] for e in ETHNICITIES) for i in range(len(total))] != total:
        raise ValueError("table 5.2: the ethnicities do not add up to the row of the republic")
    return {e: values[e][0] for e in ETHNICITIES}, dict(zip(TONGUES, total[1:]))


def citizenship() -> dict[str, int]:
    rows = data_rows("6.2", r"\d{1,3}(,\d{3})*")[:1 + len(CITIZENSHIPS)]
    if [lab for lab, _ in rows] != [HOME, *CITIZENSHIPS]:
        raise ValueError(f"table 6.2: unexpected rows {[lab for lab, _ in rows]}")
    values = {lab: [int(t.replace(",", "")) for t in tokens] for lab, tokens in rows}
    for lab, v in values.items():
        if len(v) != 8 or v[0] != sum(v[1:]):
            raise ValueError(f"table 6.2, {lab}: the age groups do not add up ({v})")
    if values[HOME][0] != POPULATION:
        raise ValueError(f"table 6.2: population {values[HOME][0]}")
    return {c: values[c][0] for c in CITIZENSHIPS}


def place_of_birth() -> dict[str, int]:
    rows = data_rows("6.3", r"\d{1,3}")[:3 + MARZES + len(BIRTH_COUNTRIES)]
    labels = [lab for lab, _ in rows]
    if labels[:2] != ["Total population", HOME] or labels[2 + MARZES] != FOREIGN \
            or labels[3 + MARZES:] != BIRTH_COUNTRIES:
        raise ValueError(f"table 6.3: unexpected rows {labels}")
    totals = [spaced(groups, 8, f"table 6.3, {lab}")[0] for lab, groups in rows]
    home, marzes, foreign, countries = totals[1], totals[2:2 + MARZES], totals[2 + MARZES], totals[3 + MARZES:]
    if totals[0] != POPULATION or home != sum(marzes) or foreign != sum(countries):
        raise ValueError("table 6.3: the marzes or the foreign countries do not add up to their subtotal")
    return {HOME: home} | dict(zip(BIRTH_COUNTRIES, countries))


def transform() -> tuple[pd.DataFrame, dict]:
    ethnicity, tongue = ethnicity_and_tongue()
    parts = tl.Partitions(SOURCE_ID)
    labels = {}
    for layer, variable, values in (("culture", "ethnicity", ethnicity), ("language", "mother_tongue", tongue),
                                    ("culture", "citizenship_country", citizenship()),
                                    ("culture", "place_of_birth", place_of_birth())):
        parts.add(COUNTRY, LEVEL, BV, YEAR, layer, variable, POPULATION, values, where=variable)
        labels[variable] = {c: ENGLISH.get(c, c) for c, n in values.items() if n}
        print(variable, len(values), "categories")
    return parts.frame(), labels


def have_raw() -> bool:
    return all((RAW / f"{t}.txt").is_file() for t in ("5.2", "6.2", "6.3"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    if not have_raw():
        print(f"Missing texts in {RAW}; run pipeline/download_armstat_armenia_census2001_timeline.py first")
        return 1
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
