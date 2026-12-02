"""Romanian census 2011 (INS, RPL 2011 final results; download_ins_romania_census2011_timeline.py) -> common format,
for the timeline (QUESTIONS.md Q84).

Reads   data/raw/romania/ins_census2011_timeline/{sR_Tab_8,sR_TAB_10,sR_TAB_13}.xls
Writes  data/processed/romania_ins_census2011_timeline.csv and the .labels_en.json sidecar

  Tab 8  ethnicity     -> culture/ethnicity
  Tab 10 mother tongue -> language/mother_tongue
  Tab 13 religion      -> religion/religion
Same rules as transform_ins_romania.py (2021): "-" = zero, "*" = confidential; where a row has confidential cells,
the published total minus the published categories is the residual "Not published (confidential)" (Q16 = B), and
rows without "*" must add up exactly; "Informatie nedisponibila" (information not available) is a published
category and is kept. `category` = the Romanian label as published (header of the table, blanks normalised).
English labels: the 2021 census ones (config/categories.yaml, romania/ins_census2021) for the same wording,
otherwise ENGLISH below (INS publishes no English edition).

Geography (rows are named): ROMANIA -> NUTS0 RO; the counties (and the Municipality of Bucharest) -> NUTS 3 by name
without diacritics, as in 2021; the NUTS 2 development regions are the sums of their counties (confidential residuals
added up too). All counties must add up to the country. Municipalities, towns and communes are not used: without
2011 boundaries their changes since 2011 cannot be checked.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_ins_romania import CONFIDENTIAL, label, norm  # noqa: E402

SOURCE_ID = "romania/ins_census2011_timeline"
RAW = schema.RAW_DIR / "romania" / "ins_census2011_timeline"
OUT = schema.PROCESSED_DIR / "romania_ins_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "romania_ins_census2011_timeline.labels_en.json"
YEAR = 2011
TABLES = {"sR_Tab_8.xls": ("culture", "ethnicity", "8. POPULATIA STABILA DUPA ETNIE"),
          "sR_TAB_10.xls": ("language", "mother_tongue", "10. POPULATIA STABILA DUPA LIMBA MATERNA"),
          "sR_TAB_13.xls": ("religion", "religion", "13. POPULATIA  STABILA DUPA RELIGIE")}
HEADER_ROW, NUMBER_ROW = 3, 4
ENGLISH: dict[str, dict[str, str]] = {   # plain English names of the 2011 wordings not in the 2021 tables
    "ethnicity": {"Romani": "Romanians",              # "Romani" (without diacritics) = Romanians in this table
                  "Chinezi": "Chinese", "Ceangai": "Csángós"},
    "mother_tongue": {"Romana": "Romanian", "Poloneza": "Polish", "Chineza": "Chinese"},
    "religion": {
        "Ortodoxa": "Orthodox", "Romano-catolica": "Roman Catholic", "Penticostala": "Pentecostal",
        "Greco-catolica": "Greek Catholic", "Baptista": "Baptist", "Adventista de ziua a saptea": "Seventh-day Adventist",
        "Musulmana": "Muslim", "Unitariana": "Unitarian", "Crestina de rit vechi": "Old Rite Christian",
        "Evanghelica lutherana": "Evangelical Lutheran", "Ortodoxa sarba": "Serbian Orthodox",
        "Evanghelica": "Evangelical", "Evanghelica de confesiune augustana": "Evangelical Church of the Augsburg Confession",
        "Mozaica": "Jewish (Mosaic)", "Armeana": "Armenian", "Alta religie": "Other religion", "Atei": "Atheists"},
}


def clean(c) -> str:
    """Header label: blanks normalised, line-break hyphens joined ("Romano- catolica"), footnote marks removed."""
    return re.sub(r"\d\)$", "", label(c).replace("- ", "-")).strip()


def number(v) -> int | None:
    if isinstance(v, str) and v.strip() == "-":
        return 0
    if isinstance(v, str) and v.strip() in (CONFIDENTIAL, CONFIDENTIAL * 2):
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v == int(v) and v >= 0:
        return int(v)
    raise ValueError(f"unexpected cell {v!r}")


def read(path: Path, title: str) -> tuple[list[str], dict[str, tuple[int, list[int | None]]]]:
    """(category labels, {'ROMANIA' or county name: (total, values)})."""
    x = pd.read_excel(path, sheet_name=0, header=None, dtype=object)
    if not str(x.iat[0, 0]).startswith(title):
        raise ValueError(f"{path.name}: title {x.iat[0, 0]!r}")
    ncat = x.shape[1] - 3                                   # name | total | categories | name
    labels = [clean(c) for c in x.iloc[HEADER_ROW, 2:2 + ncat]]
    nums = [str(c) for c in x.iloc[NUMBER_ROW, 1:2 + ncat]]
    if nums != [str(i) for i in range(1, ncat + 2)] or any(not c or c == "nan" for c in labels):
        raise ValueError(f"{path.name}: header {labels} / {nums}")
    out = {}
    for _, r in x.iloc[NUMBER_ROW + 1:].iterrows():
        name = r[0]
        if not isinstance(name, str) or pd.isna(r[1]):
            continue
        indent = len(name) - len(name.lstrip(" "))
        if name.strip() == "ROMANIA" or (indent == 2 and not name.strip()[:3] in ("A. ", "B. ")):
            key = name.strip()
            if key in out:
                raise ValueError(f"{path.name}: duplicate {key}")
            out[key] = (number(r[1]), [number(v) for v in r[2:2 + ncat]])
    return labels, out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    ro = reg[reg["region_id"].str.startswith("RO")]
    nuts3 = {norm(n): r for lv, n, r in zip(ro["level"], ro["name"], ro["region_id"]) if lv == "NUTS3"}
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    en2021 = {var: {e["original"]: e.get("en") for e in entries}
              for var, entries in (cats.get("romania/ins_census2021") or {}).items()}
    rows, labels_en = [], {}
    for fname, (layer, variable, title) in TABLES.items():
        labels, data = read(RAW / fname, title)
        counties = {k: v for k, v in data.items() if k != "ROMANIA"}
        if len(counties) != 42 or "ROMANIA" not in data:
            raise ValueError(f"{fname}: {len(counties)} counties")
        values: dict[str, dict[str, int]] = {}
        totals: dict[str, int] = {}
        for name, (total, vals) in data.items():
            rid = "RO" if name == "ROMANIA" else nuts3.get(norm(name)) or nuts3.get(norm(name.replace("MUNICIPIUL ", "")))
            if rid is None:
                raise ValueError(f"{fname}: no NUTS 3 region named {name!r}")
            published = sum(v for v in vals if v)
            rest = total - published
            if rest < 0 or (rest and None not in vals):
                raise ValueError(f"{fname} {name}: categories {published} vs total {total}")
            d = {c: v for c, v in zip(labels, vals) if v}
            if rest:
                d[schema.NOT_PUBLISHED_CONFIDENTIAL] = rest
            values[rid], totals[rid] = d, total
        if sum(totals[r] for r in totals if r != "RO") != totals["RO"]:
            raise ValueError(f"{fname}: counties do not add up to the country")
        for r in [r for r in values if len(r) == 5]:            # NUTS 2 = sums of their counties
            acc = values.setdefault(r[:4], {})
            for c, v in values[r].items():
                acc[c] = acc.get(c, 0) + v
            totals[r[:4]] = totals.get(r[:4], 0) + totals[r]
        for rid, d in values.items():
            level = "NUTS0" if rid == "RO" else "NUTS2" if len(rid) == 4 else "NUTS3"
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / totals[rid], source_id=SOURCE_ID)
                     for c, v in d.items()]
        names = list(labels) + [schema.NOT_PUBLISHED_CONFIDENTIAL]
        labels_en[variable] = {c: (c if c.startswith("Not published") else
                                   en2021.get(variable, {}).get(c) or ENGLISH[variable].get(c) or "") for c in names}
        print(fname, variable, len(values), "regions,", len(labels), "categories; without English:",
              [c for c, e in labels_en[variable].items() if not e])
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable, _ in TABLES.values()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS2", "NUTS3") and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels = transform()
    missing = {v: [c for c, e in d.items() if not e] for v, d in labels.items()}
    if any(missing.values()):
        raise ValueError(f"categories without an English label: {missing}")
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
