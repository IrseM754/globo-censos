"""Croatia, 2001 census by county (download_dzs_croatia_census2001_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/hrvatska/dzs_census2001_timeline/{H,E}01_02_0[1-4].html, {H,E}01_03_03_RH.html, H01_03_03_zupNN.html
Writes  data/processed/hrvatska_dzs_census2001_timeline.csv and the .labels_en.json sidecar

Tables 11-14 (main page: Republic of Croatia + 21 counties) -> culture/citizenship, culture/ethnicity,
language/mother_tongue, religion/religion; table 3 (place of birth, column "Ukupan broj stanovnika", rows "sv." =
both sexes) -> culture/country_of_birth. Levels: the Republic (NUTS 0 HR) and the 21 counties (NUTS 3, unchanged
since 1997; matched by name as in the 2011 and 2021 transforms). Municipalities are not used: several were created
or changed after 2001.

Header of tables 11-14: rebuilt from the cells' colspan/rowspan; each category is a leaf column. Line-break
hyphens of the printed headers ("Grko- katolička crkva") are joined. A group with a "svega" (all) column:
  - if its other columns add up to "svega" in every row (e.g. "Nacionalne manjine"), they are the categories;
  - otherwise they are subsets of it ("Pravoslavna crkva": Serbian, Bulgarian… Orthodox Church; "Nisu se izjasnili
    u smislu nacionalne pripadnosti": of which regional affiliation; "Hrvatsko": of which Croatian and other) and
    the category is "<group>, svega" (as "Hrvatsko, svega" in 2011 and 2021); the subsets are left out.
Table 3 rows: born in Croatia ("Rođeni na području Republike Hrvatske - svega", its breakdown by place within
Croatia left out), the published countries / groups of countries abroad (the subtotals "U inozemstvu - sveukupno"
and "Rođeni na području bivše SFRJ - svega" left out, checked) and "Nepoznato mjesto rođenja".
Every partition must add up exactly to the published total of its row (checked); share = value / total; '-' is
zero. `category` = the Croatian label; the English label is the one of DZS's English edition of the same table (same
column / row order, checked by count).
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

SOURCE_ID = "hrvatska/dzs_census2001_timeline"
RAW = schema.RAW_DIR / "hrvatska" / "dzs_census2001_timeline"
OUT = schema.PROCESSED_DIR / "hrvatska_dzs_census2001_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "hrvatska_dzs_census2001_timeline.labels_en.json"
YEAR = 2001
TABLES = {"02_01": ("culture", "citizenship"), "02_02": ("culture", "ethnicity"),
          "02_03": ("language", "mother_tongue"), "02_04": ("religion", "religion")}
BIRTH = ("culture", "country_of_birth")
REPUBLIC = ("REPUBLIKA HRVATSKA", "THE REPUBLIC OF CROATIA")
SKIP_ROWS = ("Postotak", "Percentage")
# table 3: subtotal rows (left out) and the born-in-Croatia row whose breakdown is left out
BORN_HR = "Rođeni na području Republike Hrvatske - svega"
ABROAD = "U inozemstvu - sveukupno"
SFRJ = "Rođeni na području bivše SFRJ - svega"
UNKNOWN_BIRTH = "Nepoznato mjesto rođenja"


def text(cell: str) -> str:
    cell = re.sub(r"<sup>.*?</sup>", "", cell, flags=re.S | re.I)          # footnote markers
    cell = re.sub(r"<br\s*/?>", " ", cell, flags=re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()


def join_hyphens(label: str) -> str:
    """'Grko- katolička crkva' -> 'Grkokatolička crkva', 'Rumunj -ska' -> 'Rumunjska' (line-break hyphens of the
    printed header); a hyphen between two words that both stand alone ('Hrvatsko- srpski', 'Croatian- Serbian',
    'Old- Catholic', 'Non- believers') is kept as '-'."""
    label = re.sub(r"(\w) -(\w)", r"\1\2", label)
    def fix(m: re.Match) -> str:
        left, right = m.group(1), m.group(2)
        if (re.search(r"(sko|ski|čko)$", left) and re.match(r"\w+(ski|sko|ska)\b", right)) \
                or right[:1].isupper() or left == "Non":
            return f"{left}-{right}"                                     # compound words: Hrvatsko-srpski
        return left + right
    return re.sub(r"(\w+)- (\w+)", fix, label)


def table_rows(path: Path) -> tuple[list[list[tuple[str, int, int]]], list[list[str]]]:
    """(header rows as (label, colspan, rowspan) cells, body rows as cell texts) of the data table of a SAS page."""
    page = path.read_text(encoding="windows-1250")
    m = re.search(r"<thead>(.*?)</thead>(.*?)</table>", page, re.S | re.I)
    if not m:
        raise ValueError(f"{path.name}: no data table")
    def cells(tr: str) -> list[tuple[str, str]]:
        return re.findall(r"<t[dh]([^>]*)>(.*?)</t[dh]>", tr, re.S | re.I)
    head = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(1), re.S | re.I):
        row = []
        for attrs, body in cells(tr):
            span = lambda a: int(s.group(1)) if (s := re.search(rf"{a}=\"?(\d+)", attrs, re.I)) else 1   # noqa: E731
            row.append((text(body), span("colspan"), span("rowspan")))
        head.append(row)
    body = [[text(b) for _, b in cells(tr)] for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(2), re.S | re.I)]
    return head, [r for r in body if r]


def leaves(head: list[list[tuple[str, int, int]]]) -> list[tuple[str, str | None]]:
    """[(leaf label, parent group label or None)] for every column, from the colspan/rowspan header grid."""
    width = sum(c[1] for c in head[0])
    grid = [[None] * width for _ in head]
    for i, row in enumerate(head):
        col = 0
        for label, cs, rs in row:
            while grid[i][col] is not None:
                col += 1
            for di in range(rs):
                for dj in range(cs):
                    grid[i + di][col + dj] = (label, (i, col))
            col += cs
    out = []
    for col in range(width):
        stack = []
        for i in range(len(head)):
            if not stack or stack[-1][1] != grid[i][col][1]:
                stack.append(grid[i][col])
        out.append((join_hyphens(stack[-1][0]), join_hyphens(stack[-2][0]) if len(stack) > 1 else None))
    return out


def num(v: str) -> int:
    return 0 if v in ("-", "") else int(v.replace(".", ""))


def categories(cols: list[tuple[str, str | None]], data: list[list[int]]) -> list[tuple[int, str]]:
    """[(column index, category label)] of a partition of the total (column 1); see the module docstring."""
    keep: list[tuple[int, str]] = []
    j = 2
    while j < len(cols):
        group = cols[j][1]
        members = [k for k in range(j, len(cols)) if cols[k][1] == group] if group else [j]
        members = members[:next((n for n, k in enumerate(members) if k != members[0] + n), len(members))]
        if group is None:
            keep.append((j, cols[j][0]))
        else:
            total = [k for k in members if cols[k][0].lower() in ("svega", "all", "total")]
            rest = [k for k in members if k not in total]
            if not total:
                keep += [(k, cols[k][0]) for k in rest]
            elif rest and all(sum(r[k] for k in rest) == r[total[0]] for r in data):
                keep += [(k, cols[k][0]) for k in rest]
            else:
                keep.append((total[0], f"{group}, {cols[total[0]][0]}"))
        j = members[-1] + 1
    return keep


def main_table(t: str, codes: dict) -> tuple[dict[str, dict[str, int]], dict[str, str]]:
    head, body = table_rows(RAW / f"H01_{t}.html")
    head_en, body_en = table_rows(RAW / f"E01_{t}.html")
    cols, cols_en = leaves(head), leaves(head_en)
    if len(cols) != len(cols_en) or cols[1][0] != "Ukupno" or cols_en[1][0] != "Total":
        raise ValueError(f"{t}: header {cols[:3]} / {len(cols_en)} English columns")
    rows = [r for r in body if r[0] not in SKIP_ROWS]
    if len(rows) != 22 or rows[0][0] not in REPUBLIC or any(len(r) != len(cols) for r in rows):
        raise ValueError(f"{t}: {len(rows)} rows / row widths")
    data = [[0, *map(num, r[1:])] for r in rows]
    keep = categories(cols, data)
    keep_en = categories(cols_en, [[0, *map(num, r[1:])] for r in body_en if r[0] not in SKIP_ROWS])
    if [j for j, _ in keep] != [j for j, _ in keep_en]:
        raise ValueError(f"{t}: Croatian and English partitions differ")
    out = {}
    for r, d in zip(rows, data):
        rid = "HR" if r[0] in REPUBLIC else codes[base.norm(r[0])]
        vals = {c: d[j] for j, c in keep}
        if sum(vals.values()) != d[1]:
            raise ValueError(f"{t} {r[0]}: categories {sum(vals.values())} != total {d[1]}")
        out[rid] = vals | {"__total": d[1]}
    return out, {c: e for (_, c), (_, e) in zip(keep, keep_en)}


def birth_page(path: Path) -> tuple[str, list[tuple[str, int]]]:
    """(area name, [(row label, both-sexes total)]) of a page of table 3."""
    head, body = table_rows(path)
    cols = leaves(head)
    if cols[1][0] not in ("Spol", "Sex") or cols[2][0] not in ("Ukupan broj stanovnika", "Total population"):
        raise ValueError(f"{path.name}: header {cols[:3]}")
    rows = [(r[0], num(r[2])) for r in body if r[1] in ("sv.", "all")]
    return rows[0][0], rows[1:]


def birth_partition(name: str, rows: list[tuple[str, int]], total: int) -> dict[str, int]:
    labels = [lab for lab, _ in rows]
    v = dict(rows)
    if len(v) != len(rows) or labels[0] != BORN_HR or labels[-1] != UNKNOWN_BIRTH:
        raise ValueError(f"{name}: rows {labels}")
    i_abroad, i_sfrj = labels.index(ABROAD), labels.index(SFRJ)
    if i_sfrj != i_abroad + 1 or sum(x for _, x in rows[1:i_abroad]) != v[BORN_HR]:
        raise ValueError(f"{name}: born in Croatia breakdown")
    sfrj = [lab for lab in labels[i_sfrj + 1:i_sfrj + 5]]
    if sum(v[c] for c in sfrj) != v[SFRJ]:
        raise ValueError(f"{name}: former SFRY republics {sfrj} do not add up to {v[SFRJ]}")
    abroad = labels[i_sfrj + 1:-1]
    if sum(v[c] for c in abroad) != v[ABROAD]:
        raise ValueError(f"{name}: countries abroad do not add up to {v[ABROAD]}")
    out = {BORN_HR: v[BORN_HR], **{c: v[c] for c in abroad}, UNKNOWN_BIRTH: v[UNKNOWN_BIRTH]}
    if sum(out.values()) != total:
        raise ValueError(f"{name}: place of birth {sum(out.values())} != total {total}")
    return out


def birth_table(codes: dict) -> tuple[dict[str, dict[str, int]], dict[str, str]]:
    out = {}
    for path in [RAW / "H01_03_03_RH.html", *sorted(RAW.glob("H01_03_03_zup*.html"))]:
        name, rows = birth_page(path)
        head, body = table_rows(path)
        total = next(num(r[2]) for r in body if r[1] == "sv.")
        rid = "HR" if name in REPUBLIC else codes[base.norm(name)]
        if rid in out:
            raise ValueError(f"{path.name}: {rid} twice")
        out[rid] = birth_partition(name, rows, total) | {"__total": total}
    name_en, rows_en = birth_page(RAW / "E01_03_03_RH.html")
    _, rows_hr = birth_page(RAW / "H01_03_03_RH.html")
    if len(rows_en) != len(rows_hr) or [x for _, x in rows_en] != [x for _, x in rows_hr]:
        raise ValueError("table 3: Croatian and English Republic pages differ")
    en = dict(zip([lab for lab, _ in rows_hr], [lab for lab, _ in rows_en]))
    return out, {c: en[c] for c in out["HR"] if c != "__total"}


def have_raw() -> bool:
    return all((RAW / f"{p}01_{t}.html").is_file() for p in "HE" for t in TABLES) \
        and (RAW / "E01_03_03_RH.html").is_file() and len(list(RAW.glob("H01_03_03_zup*.html"))) == 21


def transform() -> tuple[pd.DataFrame, dict]:
    codes = base.county_codes()
    rows, labels = [], {}
    parts = {variable: (layer, main_table(t, codes)) for t, (layer, variable) in TABLES.items()}
    parts[BIRTH[1]] = (BIRTH[0], birth_table(codes))
    for variable, (layer, (values, lab)) in parts.items():
        if len(values) != 22 or "HR" not in values:
            raise ValueError(f"{variable}: {len(values)} regions (expected HR + 21 counties)")
        counties = [r for r in values if r != "HR"]
        for c in values["HR"]:
            if sum(values[r][c] for r in counties) != values["HR"][c]:
                raise ValueError(f"{variable} {c}: counties do not add up to the Republic")
        labels[variable] = lab
        for rid, d in values.items():
            total = d.pop("__total")
            rows += [dict(region_id=rid, level="NUTS0" if rid == "HR" else "NUTS3", boundary_version=base.VERSION,
                          year=YEAR, layer=layer, variable=variable, category=c, value=v, share=v / total,
                          source_id=SOURCE_ID)
                     for c, v in d.items() if v]
        print(variable, len(lab), "categories")
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    have = {(r["variable"], r["region_id"]) for r in rows}
    for variable, (layer, _) in parts.items():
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
