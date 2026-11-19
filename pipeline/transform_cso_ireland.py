"""Irish Census 2022 SAPS (CSO) -> common format.

Files: see data/raw/eire/cso_saps2022/SOURCE.md.
  T2_2*            ethnic or cultural background   -> culture/ethnicity
  T2_4*            religion                        -> religion/religion
  T2_1*BP          place of birth                  -> culture/country_of_birth      (LEA only)
  T2_1*C           citizenship                     -> culture/citizenship_country   (LEA only)
Each table is one answer per person and its cells add up exactly to the published total (checked);
share = value / total. Zeros are not written.

`category` = the SAPS glossary description of the cell, which is in English (English source). For birthplace
and citizenship the glossary appends the column group (" - Birthplace", " -Citizenship"); that suffix names
the variable, not the category, and is dropped ("Ireland - Birthplace" -> "Ireland").

Geography:
  LEA GEOGID       -> LAU 2024 `IE_<GEOGID zero-padded to 8>` (name checked, case and dashes ignored)
  NUTS3 GEOGID     -> NUTS3 (same code)
  "Ireland" row    -> NUTS0 IE (ethnicity and religion)
Place of birth and citizenship are written only for LEAs: at NUTS3 and the State, Eurostat's census 2021
tables (cens_21cob_r3 / cens_21ctz_r3) already fill those modes. NUTS2 is not published -> 'no data'.
LEAs and NUTS3 regions are checked to add up to the State, cell by cell.

Writes data/processed/eire_cso_saps2022.parquet.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eire/cso_saps2022"
RAW = schema.RAW_DIR / "eire" / "cso_saps2022"
LEA_FILE = RAW / "SAPS_2022_CSOLEA270923.csv"
NUTS3_FILE = RAW / "SAPS_2022_nuts3270923.csv"
GLOSSARY = RAW / "Glossary_Saps_2022_REVISED_21102024.xlsx"
OUT = schema.PROCESSED_DIR / "eire_cso_saps2022.parquet"
YEAR = 2022
# variable -> (layer, cell columns, total column, levels)
TABLES = {
    "ethnicity": ("culture", ["T2_2WI", "T2_2WIT", "T2_2OW", "T2_2BBI", "T2_2AAI", "T2_2OTH", "T2_2NS"], "T2_2T",
                  ("LAU", "NUTS3", "NUTS0")),
    "religion": ("religion", ["T2_4CA", "T2_4OR", "T2_4NR", "T2_4NS"], "T2_4T", ("LAU", "NUTS3", "NUTS0")),
    "country_of_birth": ("culture", ["T2_1IEBP", "T2_1UKBP", "T2_1PLBP", "T2_1INBP", "T2_1EUBP", "T2_1RWBP"],
                         "T2_1TBP", ("LAU",)),
    "citizenship_country": ("culture", ["T2_1IEC", "T2_1UKC", "T2_1PLC", "T2_1INC", "T2_1EUC", "T2_1RWC",
                                        "T2_1NSC"], "T2_1TC", ("LAU",)),
}
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}


def glossary() -> dict[str, str]:
    """Column code -> category label (glossary description, column-group suffix dropped)."""
    ws = openpyxl.load_workbook(GLOSSARY, read_only=True).worksheets[0]
    out = {}
    for row in ws.iter_rows(values_only=True):
        cells = [c for c in row if c is not None]
        if len(cells) >= 2 and isinstance(cells[-2], str) and re.fullmatch(r"T\d+_\w+", cells[-2].strip()):
            code, desc = cells[-2].strip(), str(cells[-1]).strip()
            out[code] = re.sub(r"\s*[-–]\s*(Birthplace|Citizenship)$", "", desc)
    return out


def norm(name: str) -> str:
    return re.sub(r"[\s\-–]+", " ", str(name).casefold()).strip()


def transform() -> pd.DataFrame:
    labels = glossary()
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    names = {(bv, r): n for bv, r, n in zip(reg["boundary_version"], reg["region_id"], reg["name"])}
    lea = pd.read_csv(LEA_FILE, dtype=str, encoding="cp1252")
    nuts3 = pd.read_csv(NUTS3_FILE, dtype=str, encoding="cp1252")
    state_lea, state_n3 = lea[lea["GEOGID"] == "Ireland"], nuts3[nuts3["GEOGID"].isin(["IE0", "Ireland"])]
    lea, nuts3 = lea[lea["GEOGID"] != "Ireland"], nuts3[~nuts3["GEOGID"].isin(["IE0", "Ireland"])]
    if len(state_lea) != 1 or len(state_n3) != 1:
        raise ValueError("State row missing")
    units = []   # (region_id, level, boundary_version, row)
    for _, r in lea.iterrows():
        rid = f"IE_{r['GEOGID'].zfill(8)}"
        if norm(names.get(("LAU2024", rid), "")) != norm(r["GEOGDESC"]):
            raise ValueError(f"LEA {r['GEOGID']} {r['GEOGDESC']!r} != LAU {names.get(('LAU2024', rid))!r}")
        units.append((rid, "LAU", "LAU2024", r))
    for _, r in nuts3.iterrows():
        if norm(names.get(("NUTS2024", r["GEOGID"]), "")) != norm(r["GEOGDESC"]).replace("midlands", "midland"):
            raise ValueError(f"NUTS3 {r['GEOGID']} {r['GEOGDESC']!r} != {names.get(('NUTS2024', r['GEOGID']))!r}")
        units.append((r["GEOGID"], "NUTS3", "NUTS2024", r))
    units.append(("IE", "NUTS0", "NUTS2024", state_lea.iloc[0]))
    rows = []
    for variable, (layer, cells, total_col, levels) in TABLES.items():
        cats = [labels[c] for c in cells]
        if len(set(cats)) != len(cats):
            raise ValueError(f"{variable}: duplicated labels {cats}")
        for frame in (lea, nuts3):   # LEAs and NUTS3 add up to the State, cell by cell
            for c in cells + [total_col]:
                if frame[c].astype(int).sum() != int(state_lea.iloc[0][c]) or int(state_n3.iloc[0][c]) != int(
                        state_lea.iloc[0][c]):
                    raise ValueError(f"{variable}: {c} does not add up to the State")
        for rid, lvl, bv, r in units:
            if lvl not in levels:
                continue
            vals = {cat: int(r[c]) for cat, c in zip(cats, cells)}
            total = int(r[total_col])
            if sum(vals.values()) != total or total <= 0:
                raise ValueError(f"{variable} {rid}: partition {sum(vals.values())} != total {total}")
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                          category=c, value=v, share=v / total, source_id=SOURCE_ID) for c, v in vals.items() if v]
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for variable, (layer, _, _, levels) in TABLES.items():
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS and (lvl in levels or lvl == "LAU" or variable in ("ethnicity", "religion")):
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].unique().map(list).to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
