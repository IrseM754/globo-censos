"""Scotland's Census 2022 (National Records of Scotland) by council area -> common format (Q25 = A, Q30 = A).

Files: data/raw/uk/nrs_census2022/*.csv, downloaded from the NRS Flexible Table Builder (see SOURCE.md there;
there is no download script because the table builder sits behind a terms page and is interactive).
  UV201 Ethnic group (21 groups)      -> culture/ethnicity         (leaf groups only, without the "...: Total" sub-totals)
  UV204 Country of birth (24 groups)  -> culture/country_of_birth
  UV205 Religion (12 groups)          -> religion/religion
  UV206 Passport region (10 groups)   -> culture/passports_held    (one answer per person, as in E&W and NI)
  UV212 Main language                 -> language/main_language    (people aged 3 and over: the published
                                         "Not applicable (aged less than 3)" category is outside the question's
                                         universe and is left out, as the E&W and NI main-language tables do)

Same mode keys as England and Wales (transform_nomis_ew.py) and Northern Ireland (transform_nisra_ni.py), so the
UK area shows one button per mode with each nation's own source and year.

Disclosure control: NRS randomly adjusts every cell, so the categories of a row can differ from the published row
total by a few people (largest gap 5 people, 0.02 % of the row, in Na h-Eileanan Siar; the transform accepts up to 0.05 %). share = value / sum of the published categories of
the row (so each partition adds up to 1); values are the published cells, never re-estimated. Zeros not written.

Geography: the 32 Council Areas 2019, matched by name to the S12 codes of UKLAD2023 / local_authority; the "Total"
row (Scotland) -> UKITL2021 / ITL1 TLM. Every other UK local authority and ITL1 region -> 'no data' in this source.

Writes data/processed/uk_nrs_census2022.parquet.

Nation level (QUESTIONS.md Q122, uk_nation.py): the Scotland (TLM) ITL1 rows, already the published whole-nation
figures, re-coded to the ONS country code (UKCTRY2023 / nation); the other nations -> 'no data'.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/nrs_census2022"
RAW = schema.RAW_DIR / "uk" / "nrs_census2022"
OUT = schema.PROCESSED_DIR / "uk_nrs_census2022.parquet"
YEAR = 2022
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
SCOTLAND_ITL1 = "TLM"
SCOTLAND_TOTAL = 5_439_842  # published "Total" row of every table (checked below, not used as data)
# Largest accepted gap between the sum of a row's categories and its published total (random cell adjustment).
MAX_GAP = 0.0005
# file -> (layer, variable, total column, columns left out of the partition)
TABLES = {
    "UV201_ethnic_group_ca2019.csv": ("culture", "ethnicity", "All People", ()),
    "UV204_country_of_birth_ca2019.csv": ("culture", "country_of_birth", "Total", ()),
    "UV205_religion_ca2019.csv": ("religion", "religion", "Total", ()),
    "UV206_passport_region_ca2019.csv": ("culture", "passports_held", "Total", ()),
    "UV212_main_language_ca2019.csv": ("language", "main_language", "Total", ("Not applicable (aged less than 3)",)),
}


def read_table(path: Path) -> tuple[list[str], list[tuple[str, list[int]]]]:
    """(header labels, [(row name, cells)]) of a SuperWEB2 CSV; the trailing empty field is dropped."""
    with path.open(encoding="utf-8", newline="") as f:
        lines = list(csv.reader(f))
    start = next(i for i, r in enumerate(lines) if r and r[0] == "Council Area 2019")
    header = [c.strip() for c in lines[start - 1] if c.strip()][1:]  # first cell names the variable
    rows = []
    for r in lines[start + 1:]:
        if not r or not r[0].strip():
            break
        cells = [c for c in r[1:] if c != ""]
        if len(cells) != len(header):
            raise ValueError(f"{path.name} {r[0]!r}: {len(cells)} cells for {len(header)} columns")
        rows.append((r[0].strip(), [int(c) for c in cells]))
    return header, rows


def transform() -> pd.DataFrame:
    cat_lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    s12 = cat_lad[cat_lad["region_id"].str.startswith("S12")]
    code_by_name = {n.casefold(): c for c, n in zip(s12["region_id"], s12["name"])}
    if len(code_by_name) != 32:
        raise ValueError(f"expected 32 Scottish council areas in {LAD_VERSION}, found {len(code_by_name)}")
    rows: list[dict] = []
    for fname, (layer, variable, total_col, drop) in TABLES.items():
        header, data = read_table(RAW / fname)
        if total_col not in header or not set(drop) <= set(header):
            raise ValueError(f"{fname}: missing columns {total_col!r} / {drop}")
        cats = [c for c in header if c != total_col and c not in drop and not c.endswith(": Total")]
        if len(set(cats)) != len(cats):
            raise ValueError(f"{fname}: duplicated categories")
        idx = [header.index(c) for c in cats]
        seen = set()
        for name, cells in data:
            if name == "Total":
                rid, lvl, bv = SCOTLAND_ITL1, ITL_LEVEL, ITL_VERSION
                if cells[header.index(total_col)] != SCOTLAND_TOTAL:
                    raise ValueError(f"{fname}: Scotland total {cells[header.index(total_col)]}")
            else:
                rid, lvl, bv = code_by_name[name.casefold()], LAD_LEVEL, LAD_VERSION
            seen.add(rid)
            vals = [cells[i] for i in idx]
            # The published total minus the left-out columns is the universe of the partition.
            universe = cells[header.index(total_col)] - sum(cells[header.index(c)] for c in drop)
            s = sum(vals)
            if s <= 0 or abs(s - universe) > MAX_GAP * universe:
                raise ValueError(f"{fname} {name}: categories add up to {s}, published total {universe}")
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / s, source_id=SOURCE_ID)
                     for c, v in zip(cats, vals) if v]
        if seen != set(code_by_name.values()) | {SCOTLAND_ITL1}:
            raise ValueError(f"{fname}: council areas differ from the S12 catalog")
        for bv, lvl, ids in ((LAD_VERSION, LAD_LEVEL, cat_lad["region_id"]),
                             (ITL_VERSION, ITL_LEVEL, cat_itl["region_id"])):
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in ids if rid not in seen]
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True)


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict(), "categories")
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
