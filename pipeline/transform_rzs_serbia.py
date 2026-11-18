"""Serbian 2022 Census (RZS Excel tables) -> common format.

Inputs (data/raw/srbija/rzs_census2022/, see SOURCE.md):
  areas_1_ethnicity.xlsx                   ethnicity by area           -> culture/ethnicity
  areas_8_place_of_birth_citizenship.xlsx  place of birth x citizenship -> culture/place_of_birth,
                                                                           culture/citizenship
  municipalities_6_religion.xlsx           religion by municipality     -> religion/religion
  municipalities_7_mother_tongue.xls       mother tongue by municipality -> language/mother_tongue

Rows used: the Republic (NUTS0 RS), the four regions (NUTS2) and the 25 areas (oblasti, NUTS3),
matched by their Cyrillic names against data/boundaries/NUTS2024.regions.csv. In the municipality
tables only the area/region rows with sex "с" (total) are read. Urban/other breakdowns, the
north/south (NUTS1) rows and municipalities are skipped; the Kosovo and Metohija row is "..."
(census not conducted) and is never used.

Labels are bilingual in each header cell (Cyrillic original + English); they are split by script.
Some cells mix look-alike Latin letters into Cyrillic words ("Aлбанци"), which are normalised to
Cyrillic. Religion: the "Christian, All" subtotal is excluded; its sub-columns are prefixed with
the group label as the table shows it ("Хришћанска, православна" / "Christian, Orthodox").
Citizenship is the column "Total" of the four citizenship rows under each area in table 8.
'-' means zero. Every partition must add up exactly to the published Total (checked);
share = value / Total. All other NUTS2024 regions of the same levels get 'no data'.

Writes data/processed/srbija_rzs_census2022.csv and
data/processed/srbija_rzs_census2022.labels_en.json ({variable: {Cyrillic label: English label}}).
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "srbija/rzs_census2022"
RAW = schema.RAW_DIR / "srbija" / "rzs_census2022"
OUT = schema.PROCESSED_DIR / "srbija_rzs_census2022.csv"
LABELS_OUT = schema.PROCESSED_DIR / "srbija_rzs_census2022.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2022
LEVELS = ("NUTS0", "NUTS2", "NUTS3")
VARIABLES = {
    "ethnicity": "culture",
    "place_of_birth": "culture",
    "citizenship": "culture",
    "religion": "religion",
    "mother_tongue": "language",
}
# Line-break artefacts inside published English labels (hyphenation, lost space).
EN_FIX = {"Other langu-ages": "Other languages", "Otherreligions": "Other religions"}
# Latin letters that look identical to Cyrillic ones.
HOMOGLYPHS = str.maketrans("AaBEeKMHOoPpCcTXxy", "АаВЕеКМНОоРрСсТХху")
CYR = re.compile(r"[Ѐ-ӿ]")
LAT = re.compile(r"[A-Za-z]")


def fix_word(w: str) -> str:
    """Turn Latin look-alikes into Cyrillic inside a mostly-Cyrillic word."""
    if len(CYR.findall(w)) > len(LAT.findall(w)):
        return w.translate(HOMOGLYPHS)
    return w


def split_label(cell) -> tuple[str, str]:
    """'  Aлбанци\\n  Albanians' -> ('Албанци', 'Albanians'); 'Влашки Vlach language' -> ('Влашки', 'Vlach language')."""
    words = [fix_word(w) for w in unicodedata.normalize("NFC", str(cell)).split()]
    cyr = " ".join(w for w in words if CYR.search(w))
    en = " ".join(w for w in words if not CYR.search(w) and LAT.search(w))
    en = EN_FIX.get(en, en)
    return cyr, (en or cyr)


def norm(name) -> str:
    words = [fix_word(w) for w in unicodedata.normalize("NFC", str(name)).split()]
    s = " ".join(words).lower().replace("(град београд)", "")
    return " ".join(s.replace("–", "-").split())


def num(v) -> int:
    if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() in ("-", ""):
        return 0
    return int(v)


def region_codes() -> dict:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    rs = reg[reg["region_id"].str.startswith("RS") & reg["level"].isin(["NUTS2", "NUTS3"])]
    codes = {norm(n): (rid, lv) for n, rid, lv in zip(rs["name"], rs["region_id"], rs["level"])}
    codes["република србија"] = ("RS", "NUTS0")
    return codes


def is_number(v) -> bool:
    return isinstance(v, (int, float)) and not pd.isna(v)


def rows_out(variable: str, rid: str, level: str, total: int, vals: dict, where: str) -> list[dict]:
    if sum(vals.values()) != total:
        raise ValueError(f"{where}: partition {sum(vals.values())} != total {total}")
    return [dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                 layer=VARIABLES[variable], variable=variable, category=c, value=v,
                 share=v / total, source_id=SOURCE_ID)
            for c, v in vals.items() if v]


def read_wide(df: pd.DataFrame, variable: str, cats: list[tuple[int, str]], total_col: int,
              codes: dict, sex_col: int | None = None) -> list[dict]:
    """One row per region; categories in columns. Only the first occurrence of each region counts
    (the ethnicity table repeats the areas in a percentage block below)."""
    out, seen = [], set()
    for _, r in df.iterrows():
        key = codes.get(norm(r[0]))
        if key is None or key[0] in seen or not is_number(r[total_col]):
            continue
        if sex_col is not None and str(r[sex_col]).strip() not in ("с", "c"):
            continue
        rid, level = key
        seen.add(rid)
        out += rows_out(variable, rid, level, num(r[total_col]),
                        {c: num(r[i]) for i, c in cats}, f"{variable} {rid}")
    expected = {k[0] for k in codes.values()}
    if seen != expected:
        raise ValueError(f"{variable}: missing regions {sorted(expected - seen)}")
    return out


def header_cats(row: pd.Series, first: int, last: int, variable: str, labels: dict,
                prefix: tuple[str, str] | None = None, skip: set | None = None) -> list[tuple[int, str]]:
    cats = []
    for i in range(first, last + 1):
        if pd.isna(row[i]):
            continue
        cyr, en = split_label(row[i])
        if skip and cyr in skip:
            continue
        if prefix:
            cyr, en = f"{prefix[0]}, {cyr}", f"{prefix[1]}, {en}"
        cats.append((i, cyr))
        labels.setdefault(variable, {})[cyr] = en
    return cats


def ethnicity(codes: dict, labels: dict) -> list[dict]:
    df = pd.read_excel(RAW / "areas_1_ethnicity.xlsx", header=None)
    h = df.iloc[1]
    last = max(i for i in range(2, len(h)) if not pd.isna(h[i]) and CYR.search(str(h[i])))
    return read_wide(df, "ethnicity", header_cats(h, 2, last, "ethnicity", labels), 1, codes)


def religion(codes: dict, labels: dict) -> list[dict]:
    df = pd.read_excel(RAW / "municipalities_6_religion.xlsx", header=None)
    h1, h2 = df.iloc[1], df.iloc[2]
    group = split_label(h1[3])  # Хришћанска / Christian, sub-columns 3..7 in row 2
    cats = header_cats(h2, 4, 7, "religion", labels, prefix=group)  # 3 = "All" subtotal
    cats += header_cats(h1, 8, 15, "religion", labels)
    return read_wide(df, "religion", cats, 2, codes, sex_col=1)


def mother_tongue(codes: dict, labels: dict) -> list[dict]:
    df = pd.read_excel(RAW / "municipalities_7_mother_tongue.xls", header=None)
    cats = header_cats(df.iloc[1], 3, 23, "mother_tongue", labels)
    return read_wide(df, "mother_tongue", cats, 2, codes, sex_col=1)


def birth_and_citizenship(codes: dict, labels: dict) -> list[dict]:
    df = pd.read_excel(RAW / "areas_8_place_of_birth_citizenship.xlsx", header=None)
    h1, h2 = df.iloc[1], df.iloc[2]
    cats = []
    for i in range(2, 7):
        cyr, en = split_label(h1[i] if not pd.isna(h1[i]) else h1[3])
        if not pd.isna(h2[i]):  # SFRY group: before / after the declaration of independence
            sc, se = split_label(h2[i])
            cyr, en = f"{cyr}, {sc}", f"{en}, {se}"
        cats.append((i, cyr))
        labels.setdefault("place_of_birth", {})[cyr] = en
    out = read_wide(df, "place_of_birth", cats, 1, codes)
    seen = set()
    for idx in range(len(df)):
        key = codes.get(norm(df.iat[idx, 0]))
        if key is None or key[0] in seen or not is_number(df.iat[idx, 1]):
            continue
        seen.add(key[0])
        vals = {}
        for j in range(idx + 1, idx + 5):  # the four citizenship rows under the area
            cyr = split_label(df.iat[j, 0])[0]
            vals[cyr] = num(df.iat[j, 1])
            labels.setdefault("citizenship", {})[cyr] = " ".join(str(df.iat[j, 7]).split())
        out += rows_out("citizenship", key[0], key[1], num(df.iat[idx, 1]), vals,
                        f"citizenship {key[0]}")
    if seen != {k[0] for k in codes.values()}:
        raise ValueError("citizenship: missing regions")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    codes = region_codes()
    labels: dict = {}
    rows = (ethnicity(codes, labels) + religion(codes, labels) + mother_tongue(codes, labels)
            + birth_and_citizenship(codes, labels))
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for variable, layer in VARIABLES.items():
        for level in LEVELS:
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if (variable, rid) not in have:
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
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict(),
          "regions:", d["region_id"].nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
