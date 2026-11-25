"""Montenegrin 2023 Census (MONSTAT releases II and III) -> common format.

Reads the column "Montenegro" / "Crna Gora" (whole country) of:
  release II  Table 1  ethnicity                (categories in rows)    -> culture/ethnicity
              Table 2  religion                 (categories in columns) -> religion/religion
              Table 3  mother tongue            (rows)                  -> language/mother_tongue
              Table 4  language usually spoken  (rows)                  -> language/language_usually_spoken
  release III Table 1  citizenship              (columns)               -> culture/citizenship
              Table 4  foreign citizens by country                      -> culture/citizenship_country

citizenship_country = Table 1 with its category "Državljanstvo strane države" (foreign citizenship)
replaced by the countries of Table 4, which break down exactly that category (same published total,
46 878; checked). It is the official nested breakdown, not an estimate or a grouping. Table 4 headers
read "Državljanstvo" / "Citizenship of" over the country, so the category is that header joined to
the country ("Državljanstvo Srbije" / "Citizenship of Serbia"); its "Bez odgovora" column (foreign
citizens who did not state the country) becomes "Državljanstvo strane države – bez odgovora" so it
cannot be confused with the "Bez odgovora" of Table 1 (citizenship not stated).

`category` = label of the Montenegrin edition (_CG); English label = same cell of the _ENG edition
(both editions must carry the same figures, checked). Rows "od toga ..." ("of which ...") are
subsets and excluded. Religion: the "Hrišćanstvo / Christianity" group label is prefixed to its
sub-columns ("Hrišćanstvo, Pravoslavna" / "Christianity, Orthodox"). '-' means zero. Every partition
must add up exactly to the published Total (checked); share = value / Total.

Montenegro is one region at every NUTS level (ME, ME00, ME000), so the national figures are written
for NUTS0, NUTS2 and NUTS3. All other NUTS2024 regions of those levels get 'no data'.

Writes data/processed/crna_gora_monstat_census2023.csv and
data/processed/crna_gora_monstat_census2023.labels_en.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "crna_gora/monstat_census2023"
RAW = schema.RAW_DIR / "crna_gora" / "monstat_census2023"
OUT = schema.PROCESSED_DIR / "crna_gora_monstat_census2023.csv"
LABELS_OUT = schema.PROCESSED_DIR / "crna_gora_monstat_census2023.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2023
REGIONS = {"ME": "NUTS0", "ME00": "NUTS2", "ME000": "NUTS3"}
VARIABLES = {
    "ethnicity": "culture",
    "citizenship": "culture",
    "citizenship_country": "culture",
    "religion": "religion",
    "mother_tongue": "language",
    "language_usually_spoken": "language",
}
# Obvious typos in the English edition's labels (display only; `category` is the Montenegrin label).
EN_FIX = {"Ortodox": "Orthodox"}


def clean(v) -> str:
    return " ".join(str(v).split())


def num(v) -> int:
    if isinstance(v, str) and v.strip().replace("\xa0", "") in ("-", ""):
        return 0
    return int(v)


def load(release: str) -> tuple[dict, dict]:
    cg = pd.read_excel(RAW / f"release_{release}_CG.xlsx", sheet_name=None, header=None)
    en = pd.read_excel(RAW / f"release_{release}_ENG.xlsx", sheet_name=None, header=None)
    return list(cg.values()), list(en.values())


def rows_table(cg: pd.DataFrame, en: pd.DataFrame, variable: str, labels: dict) -> tuple[int, dict]:
    """Categories in rows: col 0 label, col 1 the 'Crna Gora' figure; starts after 'Ukupno'."""
    start = next(i for i in range(len(cg)) if clean(cg.iat[i, 0]) == "Ukupno")
    total = num(cg.iat[start, 1])
    vals = {}
    for i in range(start + 1, len(cg)):
        if pd.isna(cg.iat[i, 0]):
            break
        lab = clean(cg.iat[i, 0])
        if lab.lower().startswith("od toga"):
            continue
        if num(cg.iat[i, 1]) != num(en.iat[i, 1]):
            raise ValueError(f"{variable}: CG and ENG editions differ at row {i}")
        vals[lab] = num(cg.iat[i, 1])
        labels.setdefault(variable, {})[lab] = clean(en.iat[i, 0])
    return total, vals


def columns_table(cg: pd.DataFrame, en: pd.DataFrame, variable: str, labels: dict,
                  sub_row: int | None = None) -> tuple[int, dict]:
    """Categories in columns (value / 'u %' pairs); the 'Crna Gora' row holds the figures."""
    r = next(i for i in range(len(cg)) if clean(cg.iat[i, 0]) == "Crna Gora")
    total = num(cg.iat[r, 1])
    vals, group = {}, None
    for j in range(3, cg.shape[1], 2):
        top_cg, top_en = cg.iat[1, j], en.iat[1, j]
        if not pd.isna(top_cg):
            group = None
            if sub_row is not None and not pd.isna(cg.iat[sub_row, j]):
                group = (clean(top_cg), clean(top_en))
        if sub_row is not None and not pd.isna(cg.iat[sub_row, j]):
            lab, lab_en = clean(cg.iat[sub_row, j]), clean(en.iat[sub_row, j])
            lab_en = EN_FIX.get(lab_en, lab_en)
            lab, lab_en = f"{group[0]}, {lab}", f"{group[1]}, {lab_en}"
        elif not pd.isna(top_cg):
            lab, lab_en = clean(top_cg), clean(top_en)
        else:
            continue
        if num(cg.iat[r, j]) != num(en.iat[r, j]):
            raise ValueError(f"{variable}: CG and ENG editions differ at column {j}")
        vals[lab] = num(cg.iat[r, j])
        labels.setdefault(variable, {})[lab] = lab_en
    return total, vals


FOREIGN = "Državljanstvo strane države"


def foreign_by_country(cg: pd.DataFrame, en: pd.DataFrame, labels: dict) -> tuple[int, dict]:
    """Table 4 (foreign citizens by country): 'Crna Gora' row, country headers in row 2."""
    r = next(i for i in range(len(cg)) if clean(cg.iat[i, 0]) == "Crna Gora")
    total = num(cg.iat[r, 1])
    head_cg, head_en = clean(cg.iat[1, 3]), clean(en.iat[1, 3])
    if (head_cg, head_en) != ("Državljanstvo", "Citizenship of"):
        raise ValueError(f"citizenship_country: unexpected Table 4 header {head_cg!r} / {head_en!r}")
    vals = {}
    for j in range(3, cg.shape[1], 2):
        if pd.isna(cg.iat[2, j]):
            continue
        sub, sub_en = clean(cg.iat[2, j]), clean(en.iat[2, j])
        if sub == "Bez odgovora":
            lab, lab_en = f"{FOREIGN} – bez odgovora", "Citizenship of foreign country – no response"
        else:
            lab, lab_en = f"{head_cg} {sub}", f"{head_en} {sub_en}"
        if num(cg.iat[r, j]) != num(en.iat[r, j]):
            raise ValueError(f"citizenship_country: CG and ENG editions differ at column {j}")
        vals[lab] = num(cg.iat[r, j])
        labels.setdefault("citizenship_country", {})[lab] = lab_en
    if sum(vals.values()) != total:
        raise ValueError(f"citizenship_country: Table 4 partition {sum(vals.values())} != {total}")
    return total, vals


def nest_foreign(cit_total: int, cit: dict, foreign_total: int, foreign: dict,
                 labels: dict) -> tuple[int, dict]:
    """Replace the foreign-citizenship category of Table 1 by its Table 4 breakdown."""
    if cit.get(FOREIGN) != foreign_total:
        raise ValueError(f"citizenship_country: Table 4 total {foreign_total} != "
                         f"Table 1 '{FOREIGN}' {cit.get(FOREIGN)}")
    out = {}
    for c, v in cit.items():
        if c == FOREIGN:
            out.update(foreign)
        else:
            out[c] = v
            labels.setdefault("citizenship_country", {})[c] = labels["citizenship"][c]
    return cit_total, out


def to_rows(variable: str, total: int, vals: dict) -> list[dict]:
    if sum(vals.values()) != total:
        raise ValueError(f"{variable}: partition {sum(vals.values())} != total {total}")
    return [dict(region_id=rid, level=lv, boundary_version=VERSION, year=YEAR,
                 layer=VARIABLES[variable], variable=variable, category=c, value=v,
                 share=v / total, source_id=SOURCE_ID)
            for rid, lv in REGIONS.items() for c, v in vals.items() if v]


def transform() -> tuple[pd.DataFrame, dict]:
    labels: dict = {}
    cg2, en2 = load("II")
    cg3, en3 = load("III")
    rows = []
    rows += to_rows("ethnicity", *rows_table(cg2[0], en2[0], "ethnicity", labels))
    rows += to_rows("religion", *columns_table(cg2[1], en2[1], "religion", labels, sub_row=2))
    rows += to_rows("mother_tongue", *rows_table(cg2[2], en2[2], "mother_tongue", labels))
    rows += to_rows("language_usually_spoken",
                    *rows_table(cg2[3], en2[3], "language_usually_spoken", labels))
    cit_total, cit = columns_table(cg3[0], en3[0], "citizenship", labels)
    rows += to_rows("citizenship", cit_total, cit)
    rows += to_rows("citizenship_country",
                    *nest_foreign(cit_total, cit, *foreign_by_country(cg3[3], en3[3], labels), labels))
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    gaps = []
    for variable, layer in VARIABLES.items():
        for level in sorted(set(REGIONS.values())):
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if rid not in REGIONS:
                    gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                     value=None, share=None, source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
