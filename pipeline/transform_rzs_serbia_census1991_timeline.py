"""Serbian census of 31 March 1991 as republished by SORS in book 4 of the 2011 census
(download_rzs_serbia_census1991_timeline.py) -> common format: what Serbia shows at the first position of the
timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/srbija/rzs_census1991_timeline/G20134002.txt (`pdftotext -raw` of the book)
Writes  <out-dir>/srbija_rzs_census1991_timeline.csv and the .labels_en.json sidecar

Tables of the introductory chapter, Republic of Serbia without AP Kosovo and Metohija (NUTS0 RS), 1991 column:
  A1 "Становништво према вероисповести, по пописима 1953, 1991, 2002. и 2011."   -> religion/religion
  A2 "Становништво према матерњем језику, по пописима 1953, 1971–2011."           -> language/mother_tongue
  A3 "Становништво према националној припадности, по пописима 1948–2011."         -> culture/ethnicity
1991 totals as published: 7 759 571 in A1 and A2 ("only the data for the enumerated population": no actual data
for Bujanovac and Preševo, where most Albanians boycotted the census) and 7 822 795 in A3 ("estimated data": SORS's
own estimates for those two municipalities are included). Each table is used with its own total; nothing is
reconciled. Sub-national figures for 1991 on today's areas are not published.

Reading the text. Every table row is one line "Serbian label / English label  cell cell ..." with one cell per
census ("-" = none, "…" = not available). A3 writes numbers without separators. A1 and A2 write them with a space
as thousands separator and footnote marks glued to them ("6 876 2794)" = 6 876 279, footnote 4), so the cells of a
row are found by `split_cells`: all ways of grouping the digit groups into the known number of cells (first group
1-3 digits without leading zero, later groups exactly 3 digits, a trailing "n)" read as a footnote mark) that do
not exceed the total of their column; the row is accepted only when exactly one grouping exists. The 1991 column
must then add up exactly to the published total (A1: "Хришћанска" is the subtotal of the four Christian rows, which
must add up to it in 1991; it is not a category).

`category` = the Serbian (Cyrillic) label as published, footnote marks removed; English label = the English half
of the same row.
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

SOURCE_ID = "srbija/rzs_census1991_timeline"
STEM = "srbija_rzs_census1991_timeline"
FILE = schema.RAW_DIR / "srbija" / "rzs_census1991_timeline" / "G20134002.txt"
YEAR = 1991
# table: (first line, layer, variable, census years of the columns, label of the total row, subtotal: items)
TABLES = {
    "A1": ("Табела А1. Становништво према вероисповести, по пописима 1953, 1991, 2002. и 2011.",
           "religion", "religion", [1953, 1991, 2002, 2011], "Свега",
           {"Хришћанска": ["Православна", "Католичка", "Протестантска", "Остале хришћанске"]}),
    "A2": ("Табела А2. Становништво према матерњем језику, по пописима 1953, 1971–2011.",
           "language", "mother_tongue", [1953, 1971, 1981, 1991, 2002, 2011], "Свега", {}),
    "A3": ("Табела A3. Становништво према националној припадности, по пописима 1948–2011.",
           "culture", "ethnicity", [1948, 1953, 1961, 1971, 1981, 1991, 2002, 2011], "РЕПУБЛИКА СРБИЈА", {}),
}
NONE, NOT_AVAILABLE = "-", "…"
FOOTNOTE = re.compile(r"\s*\d{1,2}\)")
CELL_TOKEN = re.compile(r"-|…|\d+(?:\d{1,2}\))?")


def have_raw() -> bool:
    return FILE.exists()


def split_cells(tokens: list[str], n: int, limits: list[int] | None) -> list[list[int | None]]:
    """Every reading of `tokens` as n cells (int, or None for "-" / "…"); see the module docstring."""
    def options(tok: str) -> list[tuple[str, bool]]:
        """(digit string, a footnote mark was glued to it) readings of one token."""
        if not tok.endswith(")"):
            return [(tok, False)]
        digits = tok[:-1]
        return [(digits[:-k], True) for k in (1, 2) if len(digits) > k and digits[-k] != "0"]

    out: list[list[int | None]] = []

    def fits(cells: list, current: str) -> bool:
        return len(cells) < n and (limits is None or int(current) <= limits[len(cells)])

    def walk(i: int, cells: list, current: str | None, sealed: bool) -> None:
        """`current` = digits of the number being read; `sealed` = it cannot take another group of thousands."""
        if i == len(tokens) or tokens[i] in (NONE, NOT_AVAILABLE):
            if current is not None:
                if not fits(cells, current):
                    return
                cells = cells + [int(current)]
            if i == len(tokens):
                if len(cells) == n:
                    out.append(cells)
            elif len(cells) < n:
                walk(i + 1, cells + [None], None, False)
            return
        for digits, glued in options(tokens[i]):
            if current is not None and not sealed and len(digits) == 3:
                walk(i + 1, cells, current + digits, glued)            # next group of thousands
            if digits == "0" or digits[0] != "0":                      # first group of a new number
                whole = len(digits) > 3                                # a number written without separators
                if current is None:
                    walk(i + 1, cells, digits, glued or whole)
                elif fits(cells, current):
                    walk(i + 1, cells + [int(current)], digits, glued or whole)

    walk(0, [], None, False)
    return out


def table_rows(lines: list[str], first_line: str) -> list[tuple[str, str, list[str]]]:
    """[(Serbian label, English label, cell tokens)] of the table starting at `first_line`, up to its footnotes."""
    starts = [i for i, ln in enumerate(lines) if FOOTNOTE.sub("", ln).strip() == first_line]
    if len(starts) != 1:
        raise ValueError(f"table {first_line!r} found {len(starts)} times")
    rows, pending = [], None
    for ln in lines[starts[0] + 3:]:                       # title, English title, header of years
        ln = ln.strip()
        if re.match(r"\d{1,2}\) ", ln):                    # first footnote: end of the table
            break
        toks = ln.split()
        k = len(toks)
        while k and CELL_TOKEN.fullmatch(toks[k - 1]):
            k -= 1
        # a lone footnote mark right after the label ("Croatian 13)") belongs to the label
        if 0 < k < len(toks) and re.fullmatch(r"\d{1,2}\)", toks[k]):
            k += 1
        label, cells = " ".join(toks[:k]), toks[k:]
        if not cells:                                      # wrapped label: Serbian line, then English line
            pending = (pending or []) + [label]
            continue
        if pending and not label:                          # numbers alone on the line after both label lines
            if len(pending) != 2:
                raise ValueError(f"unexpected wrapped label {pending}")
            sr, en = pending
        elif pending:
            sr, en = " ".join(pending), label
        else:
            if " / " not in label:
                raise ValueError(f"row without 'Serbian / English' label: {ln!r}")
            sr, en = label.split(" / ", 1)
        pending = None
        rows.append((FOOTNOTE.sub("", sr).strip(), FOOTNOTE.sub("", en).strip(), cells))
    return rows


def read(table: str) -> tuple[int, dict[str, int], dict[str, str]]:
    """(1991 total, {Serbian label: persons in 1991}, {Serbian label: English label}) with subtotals removed."""
    first_line, _, _, years, total_label, subtotals = TABLES[table]
    lines = FILE.read_text(encoding="utf-8").splitlines()
    rows = table_rows(lines, first_line)
    n, col = len(years), years.index(YEAR)
    if rows[0][0] != total_label:
        raise ValueError(f"{table}: first row {rows[0][0]!r}")
    (totals,) = split_cells(rows[0][2], n, None) or [None]
    if totals is None or None in totals:
        raise ValueError(f"{table}: total row {rows[0][2]}")
    values, english = {}, {}
    for sr, en, toks in rows[1:]:
        readings = split_cells(toks, n, totals)
        if len(readings) != 1:
            raise ValueError(f"{table} {sr!r}: {len(readings)} readings of {toks}")
        if sr in values:
            raise ValueError(f"{table}: row {sr!r} twice")
        values[sr], english[sr] = readings[0][col], en
    for sub, items in subtotals.items():
        if values[sub] != sum(values[i] or 0 for i in items):
            raise ValueError(f"{table}: {sub} = {values[sub]}, its rows add up to {sum(values[i] or 0 for i in items)}")
        del values[sub]
    values = {k: v for k, v in values.items() if v is not None}
    return totals[col], values, english


def transform() -> tuple[pd.DataFrame, dict]:
    parts = tl.Partitions(SOURCE_ID)
    labels = {}
    for table, (_, layer, variable, *_rest) in TABLES.items():
        total, values, english = read(table)
        parts.add("RS", "NUTS0", "NUTS2024", YEAR, layer, variable, total, values, where=f"table {table}")
        labels[variable] = {k: english[k] for k, v in values.items() if v}
    return parts.frame(), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
