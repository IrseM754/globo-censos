"""Bulgarian census 2021, ethnocultural characteristics (NSI workbooks, EN + BG editions) -> common format.

Sheets (see data/raw/balgariya/nsi_census2021/SOURCE.md):
  2 ethnic group        -> culture/ethnicity
  3 mother tongue       -> language/mother_tongue
  4 religious denomination -> religion/religion
  1 ethnic group, country only, extended nomenclature -> culture/ethnicity at NUTS0

Each region uses the finest published partition: the country (NUTS0 BG) takes the extended ethnic
nomenclature of sheet 1 (19 groups + "Other" and the residuals); every other region the 5 groups of sheet 2
(Bulgarian, Turkish, Roma, Other, Cannot determine) + residuals. The published residuals "Don't want to answer"
and "Unknown" (persons added from administrative sources with no information in the registers) are kept as
categories (the questions were voluntary); every partition must add up exactly to the published total
(share = value / total). "-" is a published zero; zeros are not written.

`category` = Bulgarian label (BG edition, footnote digits removed); the English label of the same column/row
of the EN edition goes to the .labels_en.json sidecar. Both editions must carry identical figures.

Geography (EKATTE codes in column 0):
  BG                 -> NUTS0 BG (NUTS2024)
  BG31 ... BG42      -> NUTS2 (NUTS2024 code, name checked)
  BG3, BG4           -> not used (NUTS1 is not a map level)
  3-letter district  -> NUTS3: the NUTS3 of its municipalities in the official LAU 2024 -> NUTS 2024
                        correspondence (all must agree), name checked against the NUTS name
  5-character municipality -> LAU 2024 `BG_<code>` (name checked against the GISCO LAU name)
Regions of those levels without data get 'no data' (validator coverage), as for the other LAU sources.

Writes data/processed/balgariya_nsi_census2021.parquet and the .labels_en.json sidecar.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "balgariya/nsi_census2021"
RAW = schema.RAW_DIR / "balgariya" / "nsi_census2021"
BOOK = {"en": RAW / "Census2021_Ethnocultural_characteristics_EN.xlsx",
        "bg": RAW / "Census2021_Ethnocultural_characteristics_BG.xlsx"}
OUT = schema.PROCESSED_DIR / "balgariya_nsi_census2021.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "balgariya_nsi_census2021.labels_en.json"
YEAR = 2021
# sheet -> (layer, variable, expected start of the BG title)
SHEETS = {
    "2": ("culture", "ethnicity", "НАСЕЛЕНИЕ ПО ЕТНИЧЕСКА ПРИНАДЛЕЖНОСТ, СТАТИСТИЧЕСКИ РАЙОНИ"),
    "3": ("language", "mother_tongue", "НАСЕЛЕНИЕ ПО МАЙЧИН ЕЗИК, СТАТИСТИЧЕСКИ РАЙОНИ"),
    "4": ("religion", "religion", "НАСЕЛЕНИЕ ПО ВЕРОИЗПОВЕДАНИЕ, СТАТИСТИЧЕСКИ РАЙОНИ"),
}
NATIONAL_SHEET = "1"
NATIONAL_TITLE = "НАСЕЛЕНИЕ ПО ЕТНИЧЕСКА ПРИНАДЛЕЖНОСТ КЪМ"
HEADER_ROW = 3
TOTAL_LABEL = {"bg": "Общо", "en": "Total"}
CODE_RE = re.compile(r"BG\d{0,2}|[A-Z]{3}(\d{2})?")
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}
# Typos in the published English labels (display only; `category` keeps the Bulgarian label).
EN_FIXES = {"Ucrainian": "Ukrainian"}


def clean(s) -> str:
    """Label without surrounding blanks and without a trailing footnote digit ("Непоказана1")."""
    return re.sub(r"(?<=[^\d\s])\d$", "", " ".join(str(s).split()))


def number(v) -> int:
    if isinstance(v, str) and v.strip() == "-":
        return 0
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v):
        raise ValueError(f"unexpected cell value {v!r}")
    return int(v)


def sheet_rows(lang: str, sheet: str) -> list[tuple]:
    wb = openpyxl.load_workbook(BOOK[lang], read_only=True)
    try:
        return [tuple(r) for r in wb[sheet].iter_rows(values_only=True)]
    finally:
        wb.close()


def regional(sheet: str) -> tuple[list[str], list[str], dict[str, tuple[str, list[int]]]]:
    """(BG labels, EN labels, {code: (BG name, values incl. total)}) of a regional sheet."""
    bg, en = sheet_rows("bg", sheet), sheet_rows("en", sheet)
    if not str(bg[0][0]).startswith(SHEETS[sheet][2]):
        raise ValueError(f"sheet {sheet}: unexpected title {bg[0][0]!r}")
    hb = [clean(c) for c in bg[HEADER_ROW][2:] if c not in (None, "")]
    he = [clean(c) for c in en[HEADER_ROW][2:] if c not in (None, "")]
    if len(hb) != len(he) or hb[0] != TOTAL_LABEL["bg"] or he[0] != TOTAL_LABEL["en"]:
        raise ValueError(f"sheet {sheet}: headers differ: {hb} / {he}")
    data = {}
    for rb, re_ in zip(bg[HEADER_ROW + 1:], en[HEADER_ROW + 1:]):
        code = rb[0]
        if not (isinstance(code, str) and CODE_RE.fullmatch(code.strip())):
            continue
        if re_[0] != code:
            raise ValueError(f"sheet {sheet}: row order differs ({code} / {re_[0]})")
        vb = [number(v) for v in rb[2:2 + len(hb)]]
        if vb != [number(v) for v in re_[2:2 + len(hb)]]:
            raise ValueError(f"sheet {sheet} {code}: EN and BG figures differ")
        data[code.strip()] = (clean(rb[1]), vb)
    return hb, he, data


def national_ethnicity() -> tuple[list[str], list[str], list[int]]:
    """(BG labels, EN labels, values) of the extended national nomenclature; first item = total."""
    bg, en = sheet_rows("bg", NATIONAL_SHEET), sheet_rows("en", NATIONAL_SHEET)
    if not str(bg[0][0]).startswith(NATIONAL_TITLE):
        raise ValueError(f"sheet 1: unexpected title {bg[0][0]!r}")
    lb, le, vals = [], [], []
    for rb, re_ in zip(bg[HEADER_ROW:], en[HEADER_ROW:]):
        if rb[1] in (None, "") or not isinstance(rb[2], (int, float, str)) or rb[2] in ("",):
            break
        v = number(rb[2])
        if v != number(re_[2]):
            raise ValueError(f"sheet 1 {rb[1]}: EN and BG figures differ")
        lb.append(clean(rb[1]))
        le.append(EN_FIXES.get(clean(re_[1]), clean(re_[1])))
        vals.append(v)
    if lb[0] != TOTAL_LABEL["bg"] or le[0] != TOTAL_LABEL["en"]:
        raise ValueError(f"sheet 1: first row is not the total ({lb[0]} / {le[0]})")
    return lb, le, vals


def catalog() -> tuple[pd.DataFrame, dict[str, str]]:
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    lau_to_nuts3 = dict(zip(corr.iloc[:, 0], corr.iloc[:, 1]))
    return reg, lau_to_nuts3


def targets(codes: dict[str, str], reg: pd.DataFrame, lau_to_nuts3: dict[str, str]) -> dict[str, tuple]:
    """{EKATTE code: (region_id, level, boundary_version)}; `codes` = {code: BG name}."""
    name = {(bv, rid): n for bv, rid, n in zip(reg["boundary_version"], reg["region_id"], reg["name"])}
    level = {(bv, rid): lv for bv, rid, lv in zip(reg["boundary_version"], reg["region_id"], reg["level"])}
    out = {}
    munis: dict[str, set[str]] = {}
    for code, nm in codes.items():
        if code == "BG":
            out[code] = ("BG", "NUTS0", "NUTS2024")
        elif len(code) == 4:
            if level.get(("NUTS2024", code)) != "NUTS2" or clean(name[("NUTS2024", code)]) != nm:
                raise ValueError(f"{code} {nm!r}: not the NUTS2 region {name.get(('NUTS2024', code))!r}")
            out[code] = (code, "NUTS2", "NUTS2024")
        elif len(code) == 5 and not code[2:].isdigit():  # BGS01 is a municipality, BG311 is not used
            rid = f"BG_{code}"
            if ("LAU2024", rid) not in name:
                raise ValueError(f"{code} {nm!r}: no LAU 2024 unit {rid}")
            if clean(name[("LAU2024", rid)]) != nm:
                raise ValueError(f"{code}: name {nm!r} != LAU name {name[('LAU2024', rid)]!r}")
            out[code] = (rid, "LAU", "LAU2024")
            munis.setdefault(code[:3], set()).add(lau_to_nuts3[rid])
    for code, nm in codes.items():
        if len(code) == 3 and code not in ("BG3", "BG4"):
            n3 = munis.get(code, set())
            if len(n3) != 1:
                raise ValueError(f"district {code}: municipalities map to NUTS3 {sorted(n3)}")
            rid = n3.pop()
            if clean(name[("NUTS2024", rid)]) != nm:
                raise ValueError(f"district {code} {nm!r} != NUTS3 {rid} {name[('NUTS2024', rid)]!r}")
            out[code] = (rid, "NUTS3", "NUTS2024")
    return out


def rows_for(tgt: tuple, layer: str, variable: str, labels: list[str], vals: list[int]) -> list[dict]:
    rid, lvl, bv = tgt
    total, items = vals[0], vals[1:]
    if sum(items) != total:
        raise ValueError(f"{variable} {rid}: partition {sum(items)} != total {total}")
    if total <= 0:
        raise ValueError(f"{variable} {rid}: empty total")
    return [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                 category=lab, value=v, share=v / total, source_id=SOURCE_ID)
            for lab, v in zip(labels[1:], items) if v]


def transform() -> tuple[pd.DataFrame, dict]:
    reg, lau_to_nuts3 = catalog()
    rows, labels = [], {}
    nat_bg, nat_en, nat_vals = national_ethnicity()
    for sheet, (layer, variable, _) in SHEETS.items():
        hb, he, data = regional(sheet)
        labels.setdefault(variable, {}).update(dict(zip(hb[1:], he[1:])))
        tg = targets({c: nm for c, (nm, _) in data.items()}, reg, lau_to_nuts3)
        for code, (_, vals) in data.items():
            if code not in tg:
                continue
            if variable == "ethnicity" and code == "BG":
                if nat_vals[0] != vals[0]:
                    raise ValueError("ethnicity: national total differs between sheets 1 and 2")
                labels[variable].update(dict(zip(nat_bg[1:], nat_en[1:])))
                rows += rows_for(tg[code], layer, variable, nat_bg, nat_vals)
            else:
                rows += rows_for(tg[code], layer, variable, hb, vals)
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable, _ in SHEETS.values():
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    bg_lau = set(df.loc[(df["level"] == "LAU") & df["region_id"].str.startswith("BG_"), "region_id"])
    print("BG LAU without data:", sorted(bg_lau - set(d["region_id"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
