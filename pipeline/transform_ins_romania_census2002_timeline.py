"""Romanian census 2002 (INS; download_ins_romania_census2002_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/romania/ins_census2002_timeline/vol2_t1.xls
Writes  data/processed/romania_ins_census2002_timeline.csv and the .labels_en.json sidecar

  vol2_t1 (ethnicity at the 1930-2011 censuses, by county), rows of year 2002 -> culture/ethnicity
Mother tongue and religion are not produced: the 2002 tables exist only as scanned images (see the download script).

Same rules as transform_ins_romania_census2011_timeline.py: "-" = zero, "*" = fewer than 3 cases (not shown); where
a row has "*" cells, the published total minus the published categories is the residual "Not published
(confidential)" (Q16 = B), and rows without "*" must add up exactly. `category` = the Romanian label as published
(header of the table, blanks normalised, footnote numbers removed: "Ucraineni 1" -> "Ucraineni"). The categories are
the ones of this harmonised 1930-2011 table ("Sarbi, Croati, Sloveni" is one group; footnote 2: Slovenes excluded only
in 2011). English labels: those of the 2011 timeline sidecar / 2021 census for the same wording, otherwise ENGLISH
below (INS publishes no English edition of this table).

Geography (rows are named): ROMANIA -> NUTS0 RO; the 41 counties and the Municipality of Bucharest -> NUTS 3 by
name without diacritics (the 2002 counties are the current ones: no county boundary change since Ilfov was
re-established in 1997, footnote 4 refers to 1930-1977 only); the NUTS 2 development regions are the sums of their
counties (confidential residuals added up too). All counties must add up to the country.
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

SOURCE_ID = "romania/ins_census2002_timeline"
RAW = schema.RAW_DIR / "romania" / "ins_census2002_timeline"
FILE = RAW / "vol2_t1.xls"
OUT = schema.PROCESSED_DIR / "romania_ins_census2002_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "romania_ins_census2002_timeline.labels_en.json"
YEAR = 2002
LAYER, VARIABLE = "culture", "ethnicity"
TITLE = "1. POPULATIA DUPA ETNIE LA RECENSAMINTELE DIN PERIOADA 1930-2011 - JUDETE"
HEADER_ROW, NUMBER_ROW = 3, 4
ENGLISH = {"Sarbi, Croati, Sloveni": "Serbs, Croats, Slovenes"}   # wording not in the 2011/2021 tables


def have_raw() -> bool:
    return FILE.exists()


def clean(c) -> str:
    """Header label: blanks normalised, line-break hyphens joined ("Rusi-\\nLipoveni"), footnote numbers removed."""
    return re.sub(r"\s+\d$", "", label(str(c).replace("-\n", "-"))).strip()


def number(v) -> int | None:
    if isinstance(v, str) and v.strip() == "-":
        return 0
    if isinstance(v, str) and v.strip() == CONFIDENTIAL:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v == int(v) and v >= 0:
        return int(v)
    raise ValueError(f"unexpected cell {v!r}")


def read() -> tuple[list[str], dict[str, tuple[int, list[int | None]]]]:
    """(category labels, {'ROMANIA' or county name: (total, values)}) for the 2002 rows."""
    x = pd.read_excel(FILE, sheet_name=0, header=None, dtype=object)
    if label(x.iat[0, 0]) != TITLE:
        raise ValueError(f"{FILE.name}: title {x.iat[0, 0]!r}")
    ncat = x.shape[1] - 5                                   # name | year | total | categories | year | name
    labels = [clean(c) for c in x.iloc[HEADER_ROW, 3:3 + ncat]]
    nums = [str(c) for c in x.iloc[NUMBER_ROW, 2:3 + ncat]]
    if nums != [str(i) for i in range(1, ncat + 2)] or any(not c or c == "nan" for c in labels):
        raise ValueError(f"{FILE.name}: header {labels} / {nums}")
    out, name = {}, None
    for _, r in x.iloc[NUMBER_ROW + 1:].iterrows():
        if isinstance(r[0], str) and r[0].strip() and pd.isna(r[1]) and pd.isna(r[2]):
            name = r[0].strip()
            continue
        if str(r[1]).strip() != str(YEAR):
            continue
        if name is None or name in out:
            raise ValueError(f"{FILE.name}: 2002 row without a new name ({name!r})")
        out[name] = (number(r[2]), [number(v) for v in r[3:3 + ncat]])
    return labels, out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    ro = reg[reg["region_id"].str.startswith("RO")]
    nuts3 = {norm(n): r for lv, n, r in zip(ro["level"], ro["name"], ro["region_id"]) if lv == "NUTS3"}
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    known = {}
    for sid in ("romania/ins_census2011_timeline", "romania/ins_census2021"):
        for e in (cats.get(sid) or {}).get(VARIABLE, []):
            known.setdefault(e["original"], e.get("en"))
    sidecar = schema.PROCESSED_DIR / "romania_ins_census2011_timeline.labels_en.json"
    if sidecar.exists():
        for k, v in json.loads(sidecar.read_text(encoding="utf-8")).get(VARIABLE, {}).items():
            known.setdefault(k, v)
    labels, data = read()
    counties = {k: v for k, v in data.items() if k != "ROMANIA"}
    if len(counties) != 42 or "ROMANIA" not in data:
        raise ValueError(f"{FILE.name}: {len(counties)} counties")
    values: dict[str, dict[str, int]] = {}
    totals: dict[str, int] = {}
    for name, (total, vals) in data.items():
        rid = "RO" if name == "ROMANIA" else nuts3.get(norm(name)) or nuts3.get(norm(name.replace("MUNICIPIUL ", "")))
        if rid is None:
            raise ValueError(f"{FILE.name}: no NUTS 3 region named {name!r}")
        if rid in values:
            raise ValueError(f"{FILE.name}: {rid} twice")
        published = sum(v for v in vals if v)
        rest = total - published
        if rest < 0 or (rest and None not in vals):
            raise ValueError(f"{FILE.name} {name}: categories {published} vs total {total}")
        d = {c: v for c, v in zip(labels, vals) if v}
        if rest:
            d[schema.NOT_PUBLISHED_CONFIDENTIAL] = rest
        values[rid], totals[rid] = d, total
    if sorted(r for r in values if r != "RO") != sorted(nuts3.values()):
        raise ValueError("counties do not match the NUTS 3 regions")
    if sum(totals[r] for r in totals if r != "RO") != totals["RO"]:
        raise ValueError("counties do not add up to the country")
    for r in [r for r in values if len(r) == 5]:            # NUTS 2 = sums of their counties
        acc = values.setdefault(r[:4], {})
        for c, v in values[r].items():
            acc[c] = acc.get(c, 0) + v
        totals[r[:4]] = totals.get(r[:4], 0) + totals[r]
    rows = []
    for rid, d in values.items():
        level = "NUTS0" if rid == "RO" else "NUTS2" if len(rid) == 4 else "NUTS3"
        rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=LAYER,
                      variable=VARIABLE, category=c, value=v, share=v / totals[rid], source_id=SOURCE_ID)
                 for c, v in d.items()]
    names = list(labels) + [schema.NOT_PUBLISHED_CONFIDENTIAL]
    labels_en = {VARIABLE: {c: (c if c.startswith("Not published") else known.get(c) or ENGLISH.get(c) or "")
                            for c in names}}
    print(FILE.name, VARIABLE, len(values), "regions,", len(labels), "categories; without English:",
          [c for c, e in labels_en[VARIABLE].items() if not e])
    have = {r["region_id"] for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=LAYER, variable=VARIABLE,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS2", "NUTS3") and rid not in have]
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
