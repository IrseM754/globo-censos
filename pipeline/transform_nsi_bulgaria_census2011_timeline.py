"""Bulgarian census 2011 by district (NSI census results database; download_nsi_bulgaria_census2011_timeline.py) ->
common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/balgariya/nsi_census2011_timeline/{R7,R8,R10}_<district>.html
Writes  data/processed/balgariya_nsi_census2011_timeline.csv and the .labels_en.json sidecar

Tables: R7 ethnic group -> culture/ethnicity, R8 mother tongue -> language/mother_tongue, R10 religion ->
religion/religion. Only the first block of each page is used (the whole district, before the towns / villages
blocks) and only its "Общо" (total) column. The questions were voluntary and NSI distributes only the persons who
answered them (table footnote), so the published total ("Общо" row) is the persons who answered and
share = value / that total; the categories must add up to it exactly. A ".." cell (confidential, Statistics Act
art. 25) goes into the explicit residual "Not published (confidential)" = total - the published items (QUESTIONS.md
Q16 = B); "-" is a published zero.

`category` = the Bulgarian label as published. English labels: the 2021 census ones (balgariya/nsi_census2021) for
the same Bulgarian wording, otherwise the plain English name (NSI publishes no English edition of these tables).

Geography: the country (BBB -> NUTS0 BG) and the 28 districts (NUTS 3, unchanged since 1999; matched by name, with
"София" (city, SOF) = BG411 "София (столица)" and "Софийска" (SFO) = BG412 "София"); the NUTS 2 regions are the
sums of their districts. All districts must add up to the country. Municipalities are not in these tables.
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

SOURCE_ID = "balgariya/nsi_census2011_timeline"
RAW = schema.RAW_DIR / "balgariya" / "nsi_census2011_timeline"
OUT = schema.PROCESSED_DIR / "balgariya_nsi_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "balgariya_nsi_census2011_timeline.labels_en.json"
LABELS_2021 = schema.PROCESSED_DIR / "balgariya_nsi_census2021.labels_en.json"
YEAR = 2011
TABLES = {"R7": ("culture", "ethnicity"), "R8": ("language", "mother_tongue"), "R10": ("religion", "religion")}
NAME_FIX = {"София": "София (столица)", "Софийска": "София"}
ENGLISH = {   # plain English names of the 2011 categories that are not in the 2021 tables
    "ethnicity": {"Не се самоопределя": "Do not self-identify"},
    "mother_tongue": {
        "Арменски": "Armenian", "Еврейски": "Hebrew", "Влашки": "Vlach", "Руски": "Russian", "Татарски": "Tatar",
        "Арабски": "Arabic", "Гръцки": "Greek", "Македонски": "Macedonian", "Румънски": "Romanian",
        "Украински": "Ukrainian", "Не се самоопределя": "Do not self-identify"},
    "religion": {
        "Източноправославно": "Eastern Orthodox", "Католическо": "Catholic", "Протестантско": "Protestant",
        "Мюсюлмаснко-сунитско": "Muslim – Sunni", "Мюсюлманско-шиитско": "Muslim – Shia",
        "Арменско апостолическо православно": "Armenian Apostolic Orthodox",
        "Израилтянско/юдаизъм": "Israelite / Judaism", "Няма": "None", "Не се самоопределя": "Do not self-identify"},
}


def cells(tr: str) -> list[str]:
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
            for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]


def parse(path: Path) -> tuple[str, dict[str, int | None]]:
    """(selected district name, {category: total-column value, None if confidential}); first item = 'Общо'."""
    page = path.read_text(encoding="utf-8")
    m = re.search(r'<option[^>]*selected="selected"[^>]*value="([A-Z]{3})"[^>]*>([^<]*)', page) or \
        re.search(r'<option[^>]*value="([A-Z]{3})"[^>]*selected="selected"[^>]*>([^<]*)', page)
    if not m or m.group(1) != path.stem.split("_")[1]:
        raise ValueError(f"{path.name}: selected district {m and m.group(1)}")
    rows = [cells(tr) for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S)]
    head = next(i for i, r in enumerate(rows) if "0-9" in r)       # [<title>,] Общо, 0-9, 10-19, ...
    if rows[head][rows[head].index("0-9") - 1] != "Общо":
        raise ValueError(f"{path.name}: header {rows[head]}")
    start = head + 1
    while len(rows[start]) < 3 and rows[start] in (["Брой"], [""], []):    # unit row ("number") before the data
        start += 1
    out: dict[str, int | None] = {}
    for r in rows[start:]:
        if len(r) < 3 or r[0] in ("В градовете", "В селата"):
            break
        v = r[1].replace(" ", "")
        out[r[0]] = None if v == ".." else 0 if v == "-" else int(v)
        if r[0] in out and list(out).count(r[0]) > 1:
            raise ValueError(f"{path.name}: duplicate {r[0]}")
    if next(iter(out)) != "Общо" or out["Общо"] is None:
        raise ValueError(f"{path.name}: no total row")
    return html.unescape(m.group(2)).strip(), out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    bg = reg[reg["region_id"].str.startswith("BG")]
    nuts3 = {n: r for lv, n, r in zip(bg["level"], bg["name"], bg["region_id"]) if lv == "NUTS3"}
    en2021 = json.loads(LABELS_2021.read_text(encoding="utf-8"))
    rows, labels = [], {}
    for table, (layer, variable) in TABLES.items():
        values: dict[str, dict[str, int]] = {}
        for path in sorted(RAW.glob(f"{table}_*.html")):
            name, data = parse(path)
            total = data.pop("Общо")
            known = sum(v for v in data.values() if v is not None)
            if any(v is None for v in data.values()):
                data = {c: v for c, v in data.items() if v is not None}
                data[schema.NOT_PUBLISHED_CONFIDENTIAL] = total - known
            elif known != total:
                raise ValueError(f"{path.name}: categories {known} != total {total}")
            if data.get(schema.NOT_PUBLISHED_CONFIDENTIAL, 0) < 0:
                raise ValueError(f"{path.name}: published items exceed the total")
            rid = "BG" if path.stem.endswith("_BBB") else nuts3[NAME_FIX.get(name, name)]
            values[rid] = data | {"__total": total}
        if len(values) != 29 or len({r for r in values if len(r) == 5}) != 28:
            raise ValueError(f"{table}: {len(values)} regions")
        cats = sorted({c for d in values.values() for c in d})
        districts = [r for r in values if len(r) == 5]
        # the totals add up to the country; so does every category the 28 districts all publish with a figure (the
        # country page may publish a finer list, e.g. ethnic groups folded into "Друга" in the districts)
        if sum(values[r]["__total"] for r in districts) != values["BG"]["__total"]:
            raise ValueError(f"{table}: district totals do not add up to the country")
        common = set.intersection(*(set(values[r]) for r in districts)) - {"__total", schema.NOT_PUBLISHED_CONFIDENTIAL}
        finer = set(values["BG"]) - common - {"__total", schema.NOT_PUBLISHED_CONFIDENTIAL}
        for c in common:
            if finer and c.startswith("Друг"):                    # "other" is narrower in the finer national list
                continue
            if c in values["BG"] and sum(values[r][c] for r in districts) != values["BG"][c]:
                raise ValueError(f"{table} {c}: districts do not add up to the country")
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
        labels[variable] = {c: en2021.get(variable, {}).get(c) or ENGLISH[variable].get(c) or c
                            for c in cats if c != "__total"}
        missing = [c for c, e in labels[variable].items() if e == c and not c.startswith("Not published")]
        if missing:
            raise ValueError(f"{variable}: no English label for {missing}")
        print(table, variable, len(values), "regions,", len(cats) - 1, "categories")
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable in TABLES.values()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS2", "NUTS3") and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    conf = df[df["category"] == schema.NOT_PUBLISHED_CONFIDENTIAL]
    print(OUT, len(df), "rows; confidential residual max share", conf.groupby("variable")["share"].max().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
