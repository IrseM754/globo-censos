"""Norway, members of the Church of Norway in 1999 (SSB) -> common format, for the timeline (QUESTIONS.md Q125).

Reads   data/raw/norge/ssb_church_members1999_timeline/   (download_ssb_church_members1999_timeline.py)
Writes  data/processed/norge_ssb_church_members1999_timeline.csv and the .labels_en.json sidecar

The last official figure for religion in Norway up to 2000: table 2 of SSB's release of 4 October 2000, row
"I alt" of 1999: "Medlemmer i Den norske kyrkja per 1. juli 1999", "Talet på medlemmer" 3 832 666 and "Prosent av
befolkninga" 86.2. Same variable as the current figure (national_church_membership, transform_ssb_religious_
communities.py), Norway (NUTS 0) only (the table's other rows are the eleven dioceses, which are not map regions):

  Medlemmer i Den norske kyrkja                                      the published count
  Not a member of the Church of Norway (population minus members)    population minus that count

The population is that of 1 January 1999 (StatBank 07459), accepted only because members / population rounds to the
published percentage (86.2; with the population of 1 January 2000 it would be 85.6), i.e. it is the population SSB
divided by. The residual name is not published by SSB (no original exists), so the English name is the category, as
in the current figure. Year 1999.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

RAW = schema.RAW_DIR / "norge" / "ssb_church_members1999_timeline"
SOURCE_ID = "norge/ssb_church_members1999_timeline"
NAME = "norge_ssb_church_members1999_timeline"
YEAR = 1999
VARIABLE = "national_church_membership"
MEMBER = "Medlemmer i Den norske kyrkja"
NOT_MEMBER = "Not a member of the Church of Norway (population minus members)"
LABELS = {VARIABLE: {MEMBER: "Members of the Church of Norway", NOT_MEMBER: NOT_MEMBER}}
HEADING = "Medlemmer i Den norske kyrkja per 1. juli 1999"
DIOCESES = 11


def rows(page: str) -> list[list[str]]:
    """Table rows of the page as lists of cell texts (tags dropped, entities decoded, blanks collapsed)."""
    out = []
    for tr in re.findall(r"<tr\b.*?</tr>", page, flags=re.S | re.I):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).replace("\xa0", " ").strip()
                 for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", tr, flags=re.S | re.I)]
        if any(cells):
            out.append(cells)
    return out


def members(page: str) -> tuple[int, float]:
    """(members, percentage of the population) of the whole country, row "I alt" of 1999 in table 2."""
    table = rows(page)
    if not any(HEADING in c for r in table for c in r):
        raise ValueError(f"table 2: heading {HEADING!r} not found")
    start = next(i for i, r in enumerate(table) if r[0] == "1999")
    block = table[start + 1:start + 2 + DIOCESES]
    total, dioceses = block[0], block[1:]
    if not total[0].startswith("I alt") or len(total) < 9 or any(len(r) < 9 for r in dioceses):
        raise ValueError(f"table 2: unexpected rows after 1999: {block[:2]}")

    def count(cell: str) -> int:
        return int(cell.replace(" ", ""))

    n = count(total[7])
    if sum(count(r[7]) for r in dioceses) != n:
        raise ValueError("table 2: the dioceses do not add up to 'I alt'")
    return n, float(total[8].replace(",", "."))


def population() -> int:
    j = json.loads((RAW / "07459_1999.json").read_text(encoding="utf-8"))
    if list(j["dimension"]["Tid"]["category"]["index"]) != ["1999"] or len(j["value"]) != 1 \
            or list(j["dimension"]["Region"]["category"]["index"]) != ["0"]:
        raise ValueError("07459_1999.json: expected the whole country in 1999 only")
    return int(j["value"][0])


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    n, percent = members((RAW / "tab-2000-10-04-02.html").read_bytes().decode("iso-8859-1"))
    pop = population()
    if round(n / pop * 100, 1) != percent:
        raise ValueError(f"members {n} / population {pop} is not the published {percent} %")
    parts = tl.Partitions(SOURCE_ID)
    parts.add("NO", "NUTS0", "NUTS2024", YEAR, "religion", VARIABLE, pop, {MEMBER: n, NOT_MEMBER: pop - n},
              where="table 2")
    return parts.frame(), LABELS


def main() -> int:
    df, labels = transform()
    tl.write(df, labels, NAME)
    return 0


if __name__ == "__main__":
    sys.exit(main())
