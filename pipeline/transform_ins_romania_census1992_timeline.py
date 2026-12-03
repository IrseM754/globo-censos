"""Romanian census of 7 January 1992 (INS) -> common format: the figure Romania shows at the first position of the
timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/romania/ins_census2002_timeline/vol2_t1.xls (downloaded by
        download_ins_romania_census2002_timeline.py; the same official workbook, no new download)
Writes  data/processed/romania_ins_census1992_timeline.csv and the .labels_en.json sidecar

Table "1. Populatia dupa etnie la recensamintele din perioada 1930-2011 - judete" (volume II of the 2011 census final
results, INS): one row per county and census year; the rows of year 1992 -> culture/ethnicity. It is the only
machine-readable official table with 1992 figures found (the 1992 census volumes are not online; the INS site and
recensamantromania.ro reset every connection from this machine and the Internet Archive was offline when this was
written, so the other tables of volume II could not be inspected for mother tongue or religion).

Rules as in transform_ins_romania_census2002_timeline.py: "-" = zero, "*" = fewer than 3 cases (not shown); where a
row has "*" cells, the published total minus the published categories is the residual "Not published
(confidential)" (Q16 = B); rows without "*" must add up exactly. `category` = the Romanian header label as published.

Geography: ROMANIA -> NUTS0 RO; the 41 counties and the Municipality of Bucharest -> NUTS 3 by name (the table gives
1992 already in the present county structure: Ilfov has its own 1992 row, footnote 4 only concerns 1930-1977).
The counties must add up to the country (checked). NUTS 2 regions are not written: the table does not publish them
and nothing is summed here.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
import transform_ins_romania_census2002_timeline as t2002  # noqa: E402
from transform_ins_romania import label, norm  # noqa: E402

SOURCE_ID = "romania/ins_census1992_timeline"
STEM = "romania_ins_census1992_timeline"
FILE = t2002.FILE
YEAR = 1992
LAYER, VARIABLE = "culture", "ethnicity"
# English names of the same Romanian wordings in the 2002/2011 timeline sources (INS publishes no English edition)
ENGLISH = {
    "Romani": "Romanians", "Maghiari": "Hungarians", "Romi": "Roma", "Ucraineni": "Ukrainians", "Germani": "Germans",
    "Turci": "Turks", "Rusi-Lipoveni": "Lipovan Russians", "Tatari": "Tatars",
    "Sarbi, Croati, Sloveni": "Serbs, Croats, Slovenes", "Slovaci": "Slovaks", "Bulgari": "Bulgarians",
    "Greci": "Greeks", "Evrei": "Jews", "Cehi": "Czechs", "Polonezi": "Poles", "Armeni": "Armenians",
    "Alta etnie": "Other ethnicity", "Informatie nedisponibila": "Information not available",
    schema.NOT_PUBLISHED_CONFIDENTIAL: schema.NOT_PUBLISHED_CONFIDENTIAL,
}


def have_raw() -> bool:
    return FILE.exists()


def read() -> tuple[list[str], dict[str, tuple[int, list[int | None]]]]:
    """(category labels, {'ROMANIA' or county name: (total, values)}) for the 1992 rows."""
    x = pd.read_excel(FILE, sheet_name=0, header=None, dtype=object)
    if label(x.iat[0, 0]) != t2002.TITLE:
        raise ValueError(f"{FILE.name}: title {x.iat[0, 0]!r}")
    ncat = x.shape[1] - 5                                   # name | year | total | categories | year | name
    labels = [t2002.clean(c) for c in x.iloc[t2002.HEADER_ROW, 3:3 + ncat]]
    out, name = {}, None
    for _, r in x.iloc[t2002.NUMBER_ROW + 1:].iterrows():
        if isinstance(r[0], str) and r[0].strip() and pd.isna(r[1]) and pd.isna(r[2]):
            name = r[0].strip().rstrip("⁴ ").strip()        # footnote mark of Ilfov / Bucharest
            continue
        if str(r[1]).strip() != str(YEAR):
            continue
        if name is None or name in out:
            raise ValueError(f"{FILE.name}: {YEAR} row without a new name ({name!r})")
        out[name] = (t2002.number(r[2]), [t2002.number(v) for v in r[3:3 + ncat]])
    return labels, out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = tl.regions("NUTS2024")
    ro = reg[reg["region_id"].str.startswith("RO")]
    nuts3 = {norm(n): r for lv, n, r in zip(ro["level"], ro["name"], ro["region_id"]) if lv == "NUTS3"}
    labels, data = read()
    if len(data) != 43 or "ROMANIA" not in data:
        raise ValueError(f"{FILE.name}: {len(data)} territories with a {YEAR} row")
    parts = tl.Partitions(SOURCE_ID)
    totals = {}
    for name, (total, vals) in data.items():
        rid = "RO" if name == "ROMANIA" else nuts3.get(norm(name)) or nuts3.get(norm(name.replace("MUNICIPIUL ", "")))
        if rid is None:
            raise ValueError(f"{FILE.name}: no NUTS 3 region named {name!r}")
        published = sum(v for v in vals if v)
        rest = total - published
        if rest < 0 or (rest and None not in vals):
            raise ValueError(f"{FILE.name} {name}: categories {published} vs total {total}")
        d = {c: v for c, v in zip(labels, vals) if v}
        if rest:
            d[schema.NOT_PUBLISHED_CONFIDENTIAL] = rest
        parts.add(rid, "NUTS0" if rid == "RO" else "NUTS3", "NUTS2024", YEAR, LAYER, VARIABLE, total, d,
                  where=f"{FILE.name} {name}")
        totals[rid] = total
    if sorted(r for r in totals if r != "RO") != sorted(nuts3.values()):
        raise ValueError("counties do not match the NUTS 3 regions")
    if sum(v for r, v in totals.items() if r != "RO") != totals["RO"]:
        raise ValueError("counties do not add up to the country")
    df = parts.frame()
    used = set(df["category"]) - {schema.NO_DATA_CATEGORY}
    return df, {VARIABLE: {c: ENGLISH.get(c, "") for c in sorted(used)}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
