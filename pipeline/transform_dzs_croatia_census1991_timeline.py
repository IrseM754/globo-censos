"""Croatian census of 31 March 1991 as republished by DZS in the 2011 census summary tables
(download_dzs_croatia_census1991_timeline.py) -> common format: what Croatia shows at the first position of the
timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/hrvatska/dzs_census1991_timeline/usp_0{3,5}_{HR,EN}.htm
Writes  <out-dir>/hrvatska_dzs_census1991_timeline.csv and the .labels_en.json sidecar

  usp_03  "3. STANOVNIŠTVO PREMA NARODNOSTI, POPISI 1971. – 2011.", column "Popis 1991."   -> culture/ethnicity
  usp_05  "5. STANOVNIŠTVO PREMA MATERINSKOM JEZIKU, POPISI 1991., 2001. I 2011.", "Popis 1991." -> language/mother_tongue
Whole country only (NUTS0 HR). Rows: "Republika Hrvatska" = total; every other row with a number is a category
(the tables have no subtotals); "…" = not presented in 1991 (Bošnjaci: not written). The categories must add up
exactly to the total. `category` = the Croatian row label as published, footnote marks removed ("Ostali2)" ->
"Ostali"); English label = the same row of the English edition (1991 numbers checked equal).
Religion: the comparison table usp_04 only has 2001 and 2011, so there is no figure up to 2000. Counties: not
published for 1991 on the present division.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "hrvatska/dzs_census1991_timeline"
STEM = "hrvatska_dzs_census1991_timeline"
RAW = schema.RAW_DIR / "hrvatska" / "dzs_census1991_timeline"
YEAR = 1991
TABLES = {   # table: (layer, variable, Croatian title, census columns)
    "03": ("culture", "ethnicity", "3. STANOVNIŠTVO PREMA NARODNOSTI, POPISI 1971. – 2011.",
           ["Popis 1971.", "Popis 1981.", "Popis 1991.", "Popis 2001.", "Popis 2011."]),
    "05": ("language", "mother_tongue", "5. STANOVNIŠTVO PREMA MATERINSKOM JEZIKU, POPISI 1991., 2001. I 2011.",
           ["Popis 1991.", "Popis 2001.", "Popis 2011."]),
}
COLUMN = "Popis 1991."
TOTAL = {"HR": "Republika Hrvatska", "EN": "Republic of Croatia"}
NOT_PRESENTED = "…"


def have_raw() -> bool:
    return all((RAW / f"usp_{t}_{lang}.htm").exists() for t in TABLES for lang in ("HR", "EN"))


def table_rows(path: Path) -> list[list[str]]:
    text = path.read_bytes().decode("windows-1250")
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S | re.I):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]
        if any(cells):
            rows.append(cells)
    return rows


def count(s: str) -> int | None:
    if s.startswith(NOT_PRESENTED):
        return None
    if not re.fullmatch(r"\d{1,3}(\.\d{3})*", s):
        raise ValueError(f"unexpected cell {s!r}")
    return int(s.replace(".", ""))


def read(table: str, lang: str, censuses: list[str], title: str | None) -> tuple[int, list[tuple[str, int | None]]]:
    """(total, [(row label without footnote mark, 1991 number or None)])."""
    rows = table_rows(RAW / f"usp_{table}_{lang}.htm")
    if title is not None and rows[0] != [title]:
        raise ValueError(f"usp_{table}_{lang}: title {rows[0]}")
    if lang == "HR" and rows[1][-len(censuses):] != censuses:
        raise ValueError(f"usp_{table}_{lang}: census columns {rows[1]}")
    col = 1 + 2 * censuses.index(COLUMN)                  # label, then (number, %) per census
    width = 1 + 2 * len(censuses)
    total, out = None, []
    for cells in rows[3:]:
        if len(cells) != width or not cells[0] or re.match(r"\d\)", cells[0]):
            continue                                       # spacer and footnote rows
        label = re.sub(r"\s*\d\)$", "", cells[0]).strip()
        if label == TOTAL[lang]:
            total = count(cells[col])
        else:
            out.append((label, count(cells[col])))
    if total is None:
        raise ValueError(f"usp_{table}_{lang}: no total row")
    return total, out


def transform() -> tuple[pd.DataFrame, dict]:
    parts = tl.Partitions(SOURCE_ID)
    labels: dict[str, dict[str, str]] = {}
    for table, (layer, variable, title, censuses) in TABLES.items():
        total, rows = read(table, "HR", censuses, title)
        total_en, rows_en = read(table, "EN", censuses, None)
        if total != total_en or [v for _, v in rows] != [v for _, v in rows_en]:
            raise ValueError(f"usp_{table}: Croatian and English editions differ")
        values = {lab: v for lab, v in rows if v is not None}
        if len(values) != sum(v is not None for _, v in rows):
            raise ValueError(f"usp_{table}: a row label twice")
        parts.add("HR", "NUTS0", "NUTS2024", YEAR, layer, variable, total, values, where=f"usp_{table}")
        labels[variable] = {lab: en for (lab, v), (en, _) in zip(rows, rows_en) if v}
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
