"""Kosovo 2024 Census (KAS ASKdata PxWeb JSON-stat extracts) -> common format.

Uses the KOSOVA row (first municipality item), census year 2024 and sex = total of:
  census2024_05 ethnic affiliation (enumerated population) -> culture/ethnicity
  census2024_10 religion                                   -> religion/religion
  census2024_22 mother tongue                              -> language/mother_tongue
  census2024_21 place of birth                             -> culture/place_of_birth
  tab11census   country of citizenship                     -> culture/citizenship

census2024_63 (ethnic affiliation "with estimation") is downloaded but not used (QUESTIONS.md Q18).
The mother-tongue table is published only on the same basis as census2024_63 (its total equals that
table's total, checked), so it keeps KAS's estimation; this is stated in the panel note.

`category` = Albanian label (sq extract); English label = same code in the en extract (sidecar).
The item labelled "Total" is the total. Items published as ':' (no value) are skipped; at country level
they are only "Not available" (mother tongue, place of birth) and "Kosovo" in place of birth, the parent
of the three "born in Kosovo" items (same / different settlement of the municipality, different
municipality), which form the finest published partition with "Abroad". Every partition must add up
exactly to the published total (checked); share = value / total.

The KOSOVA row is written to NUTS0 XK and NUTS2 XK00 (same territory in NUTS 2024). Municipalities are
not used yet (no LAU geometry and no official municipality -> NUTS3 correspondence), so the 7 NUTS3
regions and every other NUTS2024 region of those levels get 'no data'.

Writes data/processed/kosovo_kas_census2024.csv and the .labels_en.json sidecar.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "kosovo/kas_census2024"
RAW = schema.RAW_DIR / "kosovo" / "kas_census2024"
OUT = schema.PROCESSED_DIR / "kosovo_kas_census2024.csv"
LABELS_OUT = schema.PROCESSED_DIR / "kosovo_kas_census2024.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2024
REGIONS = {"XK": "NUTS0", "XK00": "NUTS2"}
GAP_LEVELS = ("NUTS0", "NUTS2", "NUTS3")
# table -> (layer, variable, English labels of published items excluded from the partition)
TABLES = {
    "census2024_05": ("culture", "ethnicity", set()),
    "census2024_10": ("religion", "religion", set()),
    "census2024_22": ("language", "mother_tongue", set()),
    "census2024_21": ("culture", "place_of_birth", {"Kosovo"}),
    "tab11census": ("culture", "citizenship", set()),
}
# Items that may be published without a value (':') at country level.
MAY_BE_EMPTY = {"Not available", "Kosovo"}


def clean(s) -> str:
    return " ".join(str(s).split())


def load(tid: str, lang: str) -> dict:
    return json.loads((RAW / f"{tid}.{lang}.json").read_text(encoding="utf-8-sig"))


def cells(js: dict) -> list[tuple[dict, object]]:
    """[({dimension label: (item position, item label)}, value)] for every cell (row-major)."""
    dims = []
    for d in js["id"]:
        cat = js["dimension"][d]["category"]
        items = sorted(cat["index"].items(), key=lambda kv: kv[1])
        dims.append([(clean(js["dimension"][d]["label"]), pos, clean(cat["label"][code]))
                     for code, pos in items])
    return [({lab: (pos, item) for lab, pos, item in combo}, v)
            for combo, v in zip(itertools.product(*dims), js["value"])]


def dim_roles(js: dict) -> dict[str, str]:
    """Map role -> dimension label: 'year', 'muni', 'sex', 'cat' (the remaining dimension)."""
    roles = {}
    for d in js["id"]:
        lab = clean(js["dimension"][d]["label"])
        labels = set(map(clean, js["dimension"][d]["category"]["label"].values()))
        if {"2024", "2011"} <= labels:
            roles["year"] = lab
        elif len(labels) == 39:
            roles["muni"] = lab
        elif len(labels) == 1:
            roles["sex"] = lab
        else:
            roles["cat"] = lab
    if set(roles) != {"year", "muni", "sex", "cat"}:
        raise ValueError(f"unexpected dimensions: {roles}")
    return roles


def country_partition(js: dict) -> dict[int, tuple[str, object]]:
    """{category position: (label, value)} for the KOSOVA row (municipality position 0), year 2024."""
    r = dim_roles(js)
    out = {}
    for d, v in cells(js):
        if d[r["muni"]][0] == 0 and d[r["year"]][1] == str(YEAR):
            out[d[r["cat"]][0]] = (d[r["cat"]][1], v)
    return out


def read_table(tid: str, labels: dict) -> tuple[list[dict], int]:
    layer, variable, excluded = TABLES[tid]
    en, sq = load(tid, "en"), load(tid, "sq")
    first_muni = en["dimension"][en["id"][[clean(en["dimension"][d]["label"]) for d in en["id"]]
                                          .index(dim_roles(en)["muni"])]]["category"]
    if clean(min(first_muni["label"].items(), key=lambda kv: first_muni["index"][kv[0]])[1]) != "KOSOVA":
        raise ValueError(f"{tid}: first municipality item is not KOSOVA")
    p_en, p_sq = country_partition(en), country_partition(sq)
    if [v for _, v in p_en.values()] != [p_sq[k][1] for k in p_en]:
        raise ValueError(f"{tid}: en and sq extracts differ")
    totals = [pos for pos, (lab, _) in p_en.items() if lab == "Total"]
    if len(totals) != 1:
        raise ValueError(f"{tid}: no single 'Total' item")
    total = int(p_en[totals[0]][1])
    part = {}
    for pos, (e, v) in sorted(p_en.items()):
        if pos == totals[0] or e in excluded and v is None:
            continue
        if e in excluded:
            raise ValueError(f"{tid}: excluded parent item '{e}' has a value; revise the partition")
        if v is None:
            if e not in MAY_BE_EMPTY:
                raise ValueError(f"{tid}: item '{e}' published without value")
            continue
        s = clean(p_sq[pos][0])
        part[s] = int(v)
        labels.setdefault(variable, {})[s] = e
    if sum(part.values()) != total:
        raise ValueError(f"{tid}: partition {sum(part.values())} != total {total}")
    rows = [dict(region_id=rid, level=lv, boundary_version=VERSION, year=YEAR, layer=layer,
                 variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
            for rid, lv in REGIONS.items() for c, v in part.items() if v]
    return rows, total


def estimated_total() -> int:
    """Country total of census2024_63 (ethnic affiliation with estimation)."""
    p = country_partition(load("census2024_63", "en"))
    return int(next(v for lab, v in p.values() if lab == "Total"))


def transform() -> tuple[pd.DataFrame, dict, dict]:
    labels: dict = {}
    rows, totals = [], {}
    for tid in TABLES:
        r, totals[tid] = read_table(tid, labels)
        rows += r
    # Mother tongue is published on the "with estimation" basis; everything else on the enumerated one.
    enumerated = {t: n for t, n in totals.items() if t != "census2024_22"}
    if len(set(enumerated.values())) != 1 or totals["census2024_22"] != estimated_total():
        raise ValueError(f"unexpected population bases: {totals}")
    covered = {(r["layer"], r["variable"], r["region_id"]) for r in rows}
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    gaps = []
    for layer, variable, _ in TABLES.values():
        for level in GAP_LEVELS:
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if (layer, variable, rid) not in covered:
                    gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                     value=None, share=None, source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels, totals


def main() -> int:
    df, labels, totals = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict(), totals)
    return 0


if __name__ == "__main__":
    sys.exit(main())
