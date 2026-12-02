"""Bulgarian census 2001 by district (NSI 2001 census pages; download_nsi_bulgaria_census2001_timeline.py) ->
common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/balgariya/nsi_census2001_timeline/{bg,en}_{Ethnos,MotherTongue,Religion}.htm
Writes  data/processed/balgariya_nsi_census2001_timeline.csv and the .labels_en.json sidecar

Tables: Ethnos -> culture/ethnicity, MotherTongue -> language/mother_tongue, Religion -> religion/religion. Each
covers the whole population (unlike 2011, the 2001 tables include those who did not self-identify, "Не се
самоопределя", and those whose answer is not shown, "Непоказано", as published columns), so share = value /
"Общо" and the categories must add up to it exactly (checked); "-" is a published zero. No cell is suppressed.

`category` = the Bulgarian header label as published, with the line-break hyphens of the printed header joined
("Българ-<br>ска" -> "Българска"). English labels: the English edition of the same table (NSI, Census_e) for every
Bulgarian column whose figures it publishes unchanged (matched by figures in all 29 rows, checked unique); the
smaller groups the English edition folds into "Other" take the English label of the same Bulgarian wording in the
2011 timeline or 2021 sidecars (NSI publishes no English label for them in 2001).

Geography: the country ("България" -> NUTS0 BG) and the 28 districts (NUTS 3, unchanged since 1999; matched by
name, with "София (столица)" = BG411 and "София" = BG412 if printed so, or "София-град" / "София-област"); the
NUTS 2 regions are the sums of their districts (as in the 2011 timeline transform). All districts must add up to the
country. Municipalities are not in these tables.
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

SOURCE_ID = "balgariya/nsi_census2001_timeline"
RAW = schema.RAW_DIR / "balgariya" / "nsi_census2001_timeline"
OUT = schema.PROCESSED_DIR / "balgariya_nsi_census2001_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "balgariya_nsi_census2001_timeline.labels_en.json"
LABELS_OLDER = [schema.PROCESSED_DIR / "balgariya_nsi_census2011_timeline.labels_en.json",
                schema.PROCESSED_DIR / "balgariya_nsi_census2021.labels_en.json"]
YEAR = 2001
TABLES = {"Ethnos": ("culture", "ethnicity"), "MotherTongue": ("language", "mother_tongue"),
          "Religion": ("religion", "religion")}
NAME_FIX = {"София-град": "София (столица)", "София град": "София (столица)", "София-област": "София",
            "София област": "София", "Софийска": "София", "София (столица)": "София (столица)"}


def text(cell: str) -> str:
    cell = re.sub(r"<br\s*/?>", " ", cell, flags=re.I)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()
    return re.sub(r"(\w)- (\w)", r"\1\2", t)          # line-break hyphens of the printed header


def parse(path: Path) -> tuple[list[str], list[tuple[str, list[int]]]]:
    """(leaf column labels, [(row label, figures)]) of the page's table; header rebuilt from colspan/rowspan."""
    page = path.read_bytes().decode("windows-1251")
    table = re.search(r"<table[^>]*>(.*?)</table>", page, re.S | re.I).group(1)
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)(?=<tr|$)", table, re.S | re.I):
        cells = []
        for attrs, body in re.findall(r"<t([dh][^>]*)>(.*?)(?=<t[dh]|</tr|$)", tr, re.S | re.I):
            span = lambda a: int(m.group(1)) if (m := re.search(rf'{a}="?(\d+)', attrs, re.I)) else 1   # noqa: E731
            cells.append((text(body), span("colspan"), span("rowspan")))
        if cells:
            rows.append(cells)
    def numeric(s: str) -> bool:
        return bool(re.fullmatch(r"[\d ]+|-", s))
    start = next(i for i, r in enumerate(rows) if len(r) > 2 and all(numeric(c[0]) for c in r[1:]))
    head = rows[:start]
    width = sum(c[1] for c in head[0])
    grid = [[None] * width for _ in head]
    for i, r in enumerate(head):
        col = 0
        for label, cs, rs in r:
            while grid[i][col] is not None:
                col += 1
            for di in range(rs):
                for dj in range(cs):
                    grid[i + di][col + dj] = label
            col += cs
    leaves = [grid[-1][j] for j in range(width)]
    data = []
    for r in rows[start:]:
        if len(r) != width:
            raise ValueError(f"{path.name}: row {r[0][0]} has {len(r)} cells, header {width}")
        data.append((r[0][0], [0 if c[0] == "-" else int(c[0].replace(" ", "")) for c in r[1:]]))
    return leaves, data


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    bg = reg[reg["region_id"].str.startswith("BG")]
    nuts3 = {n: r for lv, n, r in zip(bg["level"], bg["name"], bg["region_id"]) if lv == "NUTS3"}
    older = [json.loads(p.read_text(encoding="utf-8")) for p in LABELS_OLDER]
    rows, labels = [], {}
    for page, (layer, variable) in TABLES.items():
        cols, data = parse(RAW / f"bg_{page}.htm")
        cols_en, data_en = parse(RAW / f"en_{page}.htm")
        if cols[:2] != ["Област", "Общо"] or len(data) != 29 or data[0][0] != "България":
            raise ValueError(f"{page}: header {cols[:2]}, {len(data)} rows, first {data[0][0]}")
        if len(data_en) != 29 or [d[0] for _, d in data] != [d[0] for _, d in data_en]:
            raise ValueError(f"{page}: English edition rows / totals differ")
        cats = cols[2:]
        # English label: the English column with the same figures in every row
        en = {}
        for j, c in enumerate(cats, start=1):
            same = [cols_en[k + 1] for k in range(1, len(cols_en) - 1)
                    if all(d[j] == e[k] for (_, d), (_, e) in zip(data, data_en))]
            if len(same) == 1:
                en[c] = same[0]
            elif len(same) > 1:
                raise ValueError(f"{page} {c}: several English columns {same}")
            else:
                # same wording, also when 2001 prints it in two words ("Източно православно")
                en[c] = next((o[variable][k] for k in (c, c.replace(" ", "")) for o in older
                              if k in o.get(variable, {})), None)
        missing = [c for c, e in en.items() if not e]
        if missing:
            raise ValueError(f"{variable}: no English label for {missing}")
        labels[variable] = en
        values: dict[str, dict[str, int]] = {}
        for name, d in data:
            total, vals = d[0], dict(zip(cats, d[1:]))
            if sum(vals.values()) != total:
                raise ValueError(f"{page} {name}: categories {sum(vals.values())} != total {total}")
            rid = "BG" if name == "България" else nuts3[NAME_FIX.get(name, name)]
            if rid in values:
                raise ValueError(f"{page}: {rid} twice")
            values[rid] = vals | {"__total": total}
        districts = [r for r in values if len(r) == 5]
        if len(districts) != 28:
            raise ValueError(f"{page}: {len(districts)} districts")
        for c in [*cats, "__total"]:
            if sum(values[r][c] for r in districts) != values["BG"][c]:
                raise ValueError(f"{page} {c}: districts do not add up to the country")
        for r in districts:                                        # NUTS 2 = sums of their districts
            acc = values.setdefault(r[:4], {})
            for c, v in values[r].items():
                acc[c] = acc.get(c, 0) + v
        for rid, d in values.items():
            total = d.pop("__total")
            level = "NUTS0" if rid == "BG" else "NUTS2" if len(rid) == 4 else "NUTS3"
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in d.items() if v]
        print(page, variable, len(values), "regions,", len(cats), "categories")
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable in TABLES.values()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS2", "NUTS3") and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def have_raw() -> bool:
    return all((RAW / f"{lang}_{page}.htm").is_file() for lang in ("bg", "en") for page in TABLES)


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
