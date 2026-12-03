"""Northern Ireland Census 2021 main statistics (NISRA) -> common format (QUESTIONS.md Q25 = A).

Files: see data/raw/uk/nisra_census2021/SOURCE.md (pipeline/download_nisra_ni.py).
  MS-B01 Ethnic group                -> culture/ethnicity         (14 groups)
  MS-B19 Religion                    -> religion/religion         (8)
  MS-B12 Main language               -> language/main_language    (18; usual residents aged 3+)
  MS-A16 Country of birth (basic)    -> culture/country_of_birth  (12)
  MS-A20 Passports held (person based, classification 1) -> culture/passports_held (8)

Each table is one answer per person and, in every row, the categories add up exactly to the published total
(checked); share = value / total. Zeros not written. Labels: the column headers as published, with the
"[note n]" markers and line breaks removed ("Europe: \\nUnited Kingdom:\\n Northern Ireland" ->
"Europe: United Kingdom: Northern Ireland").

Geography: the 11 Local Government Districts (sheet LGD, N09 codes) -> UKLAD2023 / local_authority (codes and
names checked against the ONS catalog); Northern Ireland (sheet NI, N92000002) -> UKITL2021 / ITL1 TLN.
Every other UK local authority and ITL1 region -> 'no data' in this source.

Writes data/processed/uk_nisra_census2021.parquet.

Nation level (QUESTIONS.md Q122, uk_nation.py): the Northern Ireland (TLN) ITL1 rows, already the published whole-nation
figures, re-coded to the ONS country code (UKCTRY2023 / nation); the other nations -> 'no data'.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/nisra_census2021"
RAW = schema.RAW_DIR / "uk" / "nisra_census2021"
OUT = schema.PROCESSED_DIR / "uk_nisra_census2021.parquet"
YEAR = 2021
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
NI_CODE, NI_ITL1 = "N92000002", "TLN"
# file stem -> (layer, variable, expected total label)
TABLES = {
    "census-2021-ms-b01": ("culture", "ethnicity", "All usual residents"),
    "census-2021-ms-b19": ("religion", "religion", "All usual residents"),
    "census-2021-ms-b12": ("language", "main_language", "All usual residents aged 3 and over"),
    "census-2021-ms-a16": ("culture", "country_of_birth", "All usual residents"),
    "census-2021-ms-a20": ("culture", "passports_held", "All usual residents"),
}


def clean_label(s) -> str:
    """Header as published without "[note n]" markers and line breaks."""
    s = re.sub(r"/\s*\n\s*", "/", re.sub(r"\[notes?\s[\d,\s]+\]", " ", str(s)))
    return " ".join(s.split())


def read_sheet(path: Path, sheet: str) -> tuple[str, list[str], list[tuple[str, str, int, list[int]]]]:
    """(total label, categories, [(code, name, total, values)]) from the counts table of a sheet."""
    ws = openpyxl.load_workbook(path, read_only=True)[sheet]
    rows = list(ws.iter_rows(values_only=True))
    h = next(i for i, r in enumerate(rows) if r and r[0] == "Geography")
    header = [clean_label(c) for c in rows[h] if c is not None]
    if header[1] != "Geography code":
        raise ValueError(f"{path.name}/{sheet}: unexpected header {header[:3]}")
    n = len(header)
    out = []
    for r in rows[h + 1:]:
        if not r or r[0] is None:
            break
        name, code, total, vals = clean_label(r[0]), str(r[1]).strip(), r[2], list(r[3:n])
        if not all(isinstance(v, int) for v in [total, *vals]):
            raise ValueError(f"{path.name}/{sheet} {code}: non-integer cell")
        out.append((code, name, total, vals))
    return header[2], header[3:], out


def transform() -> pd.DataFrame:
    cat_lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    lad_names = dict(zip(cat_lad["region_id"], cat_lad["name"]))
    ni_lads = {c for c in cat_lad["region_id"] if c.startswith("N09")}
    rows = []
    for stem, (layer, variable, total_label) in TABLES.items():
        path = RAW / f"{stem}.xlsx"
        tl, cats, lgd = read_sheet(path, "LGD")
        tl2, cats2, ni = read_sheet(path, "NI")
        if tl != total_label or tl2 != tl or cats2 != cats or len(set(cats)) != len(cats):
            raise ValueError(f"{stem}: unexpected total label or categories")
        if {c for c, *_ in lgd} != ni_lads or [c for c, *_ in ni] != [NI_CODE]:
            raise ValueError(f"{stem}: geography codes differ from the LGD catalog")
        units = []
        for code, name, total, vals in lgd:
            if name.casefold() != lad_names[code].casefold():
                raise ValueError(f"{stem} {code}: {name!r} != {lad_names[code]!r}")
            units.append((code, LAD_LEVEL, LAD_VERSION, total, vals))
        units.append((NI_ITL1, ITL_LEVEL, ITL_VERSION, ni[0][2], ni[0][3]))
        for rid, lvl, bv, total, vals in units:
            if total <= 0 or sum(vals) != total:
                raise ValueError(f"{stem} {rid}: categories add up to {sum(vals)}, total {total}")
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in zip(cats, vals) if v]
        covered = {r["region_id"] for r in rows if r["variable"] == variable}
        for bv, lvl, ids in ((LAD_VERSION, LAD_LEVEL, cat_lad["region_id"]),
                             (ITL_VERSION, ITL_LEVEL, cat_itl["region_id"])):
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in ids if rid not in covered]
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True)


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].unique().map(list).to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
