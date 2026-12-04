"""Croatia, 2011 census by county (download_dzs_croatia_census2011_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/hrvatska/dzs_census2011_timeline/{h,e}<table>_RH.html
Writes  data/processed/hrvatska_dzs_census2011_timeline.csv and the .labels_en.json sidecar

Same tables, variables and rules as transform_dzs_croatia.py (2021): ethnicity, religion, citizenship, mother tongue,
plus country of birth from table 16 (place of birth and sex; see birth()),
for the Republic of Croatia (NUTS 0) and the 21 counties (NUTS 3, unchanged since 1997; matched by name as in the
2021 transform). The header of each HTML table is rebuilt from its cells (colspan/rowspan): each category is a leaf
column; a leaf named "svega" (all) takes its group's name ("Hrvatsko, svega", as in 2021), and "Od toga: …" columns
(subsets of the column before) are left out. The categories must add up exactly to the published total of every row
(checked); share = value / total; '-' is zero. `category` = the Croatian label; the English label is the one of DZS's
English edition of the same table (same column order, checked by count).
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
import transform_dzs_croatia as base  # noqa: E402

SOURCE_ID = "hrvatska/dzs_census2011_timeline"
RAW = schema.RAW_DIR / "hrvatska" / "dzs_census2011_timeline"
OUT = schema.PROCESSED_DIR / "hrvatska_dzs_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "hrvatska_dzs_census2011_timeline.labels_en.json"
YEAR = 2011
TABLES = {"01_01_04": ("culture", "ethnicity"), "01_01_10": ("religion", "religion"),
          "01_01_06": ("culture", "citizenship"), "01_01_08": ("language", "mother_tongue")}
# table 16, population by place of birth and sex (Republic and counties on its first page)
BIRTH_TABLE, BIRTH = "01_01_25", ("culture", "country_of_birth")


def text(cell: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<br\s*/?>", " ", re.sub(r"<(?!br)[^>]+>", "", cell)))).strip()


def parse(path: Path) -> tuple[list[str], list[list[str]]]:
    """(leaf column names, data rows) of a SAS HTML table: header rows rebuilt from colspan/rowspan."""
    page = path.read_text(encoding="windows-1250")
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = []
        for attrs, body in re.findall(r"<t[dh]([^>]*)>(.*?)</t[dh]>", tr, re.S):
            span = lambda a: int(m.group(1)) if (m := re.search(rf'{a}="?(\d+)', attrs)) else 1   # noqa: E731
            cells.append((text(body), span("colspan"), span("rowspan")))
        rows.append(cells)
    rows = [r for r in rows if len(r) > 1]              # drop the title row
    data_start = next(i for i, r in enumerate(rows) if r[0][0] in ("Republika Hrvatska", "Republic of Croatia"))
    # header grid: grid[row][col] = (label, top-left cell of a span)
    width = sum(c[1] for c in rows[0])
    grid = [[None] * width for _ in range(data_start)]
    for i, r in enumerate(rows[:data_start]):
        col = 0
        for label, cs, rs in r:
            while grid[i][col] is not None:
                col += 1
            for di in range(rs):
                for dj in range(cs):
                    grid[i + di][col + dj] = (label, (i, col))
            col += cs
    leaves = []
    for col in range(width):
        stack = []
        for i in range(data_start):
            if not stack or stack[-1][1] != grid[i][col][1]:
                stack.append(grid[i][col])
        leaf = stack[-1][0]
        if leaf.lower() in ("svega", "all") and len(stack) > 1:
            leaf = f"{stack[-2][0]}, {leaf}"
        leaves.append(leaf)
    return leaves, [[c[0] for c in r] for r in rows[data_start:]]


def num(v: str) -> int:
    return 0 if v in ("-", "") else int(v.replace(".", ""))


def birth(codes: dict) -> tuple[list[dict], dict]:
    """Table 16: born in the Republic of Croatia (its "svega" column; the columns by place within Croatia are its
    breakdown and are left out), the countries of the "born abroad" group (its "svega" is checked against their
    sum and is not a category) and "Nepoznato" (unknown). Rows of both sexes ("sv.")."""
    cols, data = parse(RAW / f"h{BIRTH_TABLE}_RH.html")
    cols_en, _ = parse(RAW / f"e{BIRTH_TABLE}_RH.html")
    groups = [j for j, c in enumerate(cols) if c.endswith(", svega")]
    if len(cols) != len(cols_en) or len(groups) != 2 or groups[0] != 3 or cols[1] != "Spol" or cols[-1] != "Nepoznato":
        raise ValueError(f"{BIRTH_TABLE}: unexpected header {cols}")
    home, abroad = groups
    countries = list(range(abroad + 1, len(cols) - 1))
    keep = [home] + countries + [len(cols) - 1]
    rows, seen, name = [], set(), ""
    for r in data:
        name = r[0] or name
        if r[1] != "sv.":
            continue
        rid, level = ("HR", "NUTS0") if name == "Republika Hrvatska" else (codes[base.norm(name)], "NUTS3")
        total = num(r[2])
        vals = {cols[j]: num(r[j]) for j in keep}
        if sum(num(r[j]) for j in countries) != num(r[abroad]) or sum(vals.values()) != total:
            raise ValueError(f"{BIRTH_TABLE} {name}: categories {sum(vals.values())} != total {total}")
        seen.add(rid)
        rows += [dict(region_id=rid, level=level, boundary_version=base.VERSION, year=YEAR, layer=BIRTH[0],
                      variable=BIRTH[1], category=c, value=v, share=v / total, source_id=SOURCE_ID)
                 for c, v in vals.items() if v]
    if len(seen) != 22:
        raise ValueError(f"{BIRTH_TABLE}: {len(seen)} regions (expected HR + 21 counties)")
    print(BIRTH_TABLE, BIRTH[1], len(keep), "categories")
    return rows, {cols[j]: cols_en[j] for j in keep}


def transform() -> tuple[pd.DataFrame, dict]:
    codes = base.county_codes()
    rows, labels = [], {}
    for t, (layer, variable) in TABLES.items():
        cols, data = parse(RAW / f"h{t}_RH.html")
        cols_en, _ = parse(RAW / f"e{t}_RH.html")
        if len(cols) != len(cols_en) or cols[1] != "Ukupno":
            raise ValueError(f"{t}: header {cols[:3]} / {len(cols_en)} English columns")
        keep = [j for j in range(2, len(cols)) if not cols[j].lower().startswith("od toga")]
        labels[variable] = {cols[j]: cols_en[j] for j in keep}
        seen = set()
        for r in data:
            name = r[0]
            if name == "%" or not name:
                continue
            rid, level = ("HR", "NUTS0") if name == "Republika Hrvatska" else (codes[base.norm(name)], "NUTS3")
            total = num(r[1])
            vals = {cols[j]: num(r[j]) for j in keep}
            if sum(vals.values()) != total:
                raise ValueError(f"{t} {name}: categories {sum(vals.values())} != total {total}")
            seen.add(rid)
            rows += [dict(region_id=rid, level=level, boundary_version=base.VERSION, year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in vals.items() if v]
        if len(seen) != 22:
            raise ValueError(f"{t}: {len(seen)} regions (expected HR + 21 counties)")
        print(t, variable, len(keep), "categories")
    birth_rows, labels[BIRTH[1]] = birth(codes)
    rows += birth_rows
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    have = {(r["variable"], r["region_id"]) for r in rows}
    for layer, variable in [*TABLES.values(), BIRTH]:
        for level in ("NUTS0", "NUTS3"):
            rows += [dict(region_id=rid, level=level, boundary_version=base.VERSION, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in reg.loc[reg["level"] == level, "region_id"] if (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
