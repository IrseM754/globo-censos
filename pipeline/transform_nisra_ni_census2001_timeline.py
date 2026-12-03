"""Northern Ireland Census 2001 key statistics (NISRA) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/uk/nisra_census2001_timeline/census-2001-ks*.xlsx   (download_nisra_ni_census2001_timeline.py)
Writes  data/processed/uk_nisra_census2001_timeline.csv and the .labels_en.json sidecar (--out-dir to change)

The 2001 counterparts of the 2011 modes of transform_nisra_ni_census2011_timeline.py (same layers and variables):
  KS06  Ethnic group      -> culture/ethnicity        (12)
  KS05  Country of birth  -> culture/country_of_birth (7: Northern Ireland, England, Scotland, Wales, Republic of
                                                       Ireland, Other EU countries, Elsewhere)
  KS07A Religion          -> religion/religion        (7; "No religion or religion not stated" is one published
                                                       category)
The 2001 census asked no main-language or passport question: no 2001 counterpart of those modes.
Labels: the count columns as published, without the table's variable prefix ("Ethnic group: White" -> "White") and
"[note n]" markers; the percentage columns are not used. Small counts are adjusted (disclosure control): in every
row the categories add up exactly to the published total (checked), but the 11 districts add up to Northern Ireland
only approximately (checked within MAX_ABS_DIFF per column); share = value / total. Zeros not written.

Geography: sheet LGD2014 = the 11 Local Government Districts in use since 2015 (N09000001-N09000011, same codes and
names as UKLAD2023; checked), as published by NISRA in 2017 by assembling the 2001 census building bricks into the
new districts (NISRA's figures, nothing re-estimated here). The 26 pre-2015 districts (sheet LGD) are not used. Sheet
NI -> UKITL2021 / ITL1 TLN. Every other UK local authority and ITL1 region -> 'no data' in this source.

Nation level (QUESTIONS.md Q122, uk_nation.py): the Northern Ireland (TLN) ITL1 rows, already the published whole-nation
figures, re-coded to the ONS country code (UKCTRY2023 / nation); the other nations -> 'no data'.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/nisra_census2001_timeline"
RAW = schema.RAW_DIR / "uk" / "nisra_census2001_timeline"
NAME = "uk_nisra_census2001_timeline"
YEAR = 2001
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
NI_ITL1 = "TLN"
TOTAL = "All persons"
MAX_ABS_DIFF = 50  # districts vs Northern Ireland, per column (small count adjustment)
# file stem -> (layer, variable, variable prefix of the count columns)
TABLES = {
    "census-2001-ks06": ("culture", "ethnicity", "Ethnic group: "),
    "census-2001-ks05": ("culture", "country_of_birth", "Country of birth: "),
    "census-2001-ks07a": ("religion", "religion", "Religion: "),
}


def have_raw() -> bool:
    return all((RAW / f"{s}.xlsx").is_file() for s in TABLES)


def clean(s) -> str:
    return " ".join(re.sub(r"\[notes?\s[^\]]*\]", " ", str(s)).split())


def read_sheet(path: Path, sheet: str, prefix: str) -> tuple[list[str], list[tuple[str, str, int, list[int]]]]:
    """(categories, [(code or '', name, total, counts)]) of a key statistics sheet (sheet NI has no code column)."""
    rows = list(openpyxl.load_workbook(path, read_only=True)[sheet].iter_rows(values_only=True))
    h = next(i for i, r in enumerate(rows) if r and len(r) > 2 and TOTAL in [clean(c) for c in r[1:3]])
    header = [clean(c) for c in rows[h] if c is not None]
    t = header.index(TOTAL)
    if t not in (1, 2) or (t == 2 and not header[1].lower().endswith("code")):
        raise ValueError(f"{path.name}/{sheet}: unexpected header {header[:3]}")
    count_cols = [c for c in header[t + 1:] if not c.endswith("(%)")]
    if [c for c in header[t + 1:] if c.endswith("(%)")] != [f"{c} (%)" for c in count_cols]:
        raise ValueError(f"{path.name}/{sheet}: counts and percentages differ")
    if not all(c.startswith(prefix) for c in count_cols):
        raise ValueError(f"{path.name}/{sheet}: columns without prefix {prefix!r}")
    cats = [c[len(prefix):] for c in count_cols]
    out = []
    for r in rows[h + 1:]:
        if not r or r[0] is None:
            break
        code = str(r[1]).strip() if t == 2 else ""
        total, vals = r[t], list(r[t + 1:t + 1 + len(cats)])
        if not all(isinstance(v, int) for v in [total, *vals]):
            raise ValueError(f"{path.name}/{sheet} {r[0]}: non-integer cell")
        out.append((code, clean(r[0]), total, vals))
    return cats, out


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    cat_lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    lad_names = dict(zip(cat_lad["region_id"], cat_lad["name"]))
    ni_lads = {c for c in cat_lad["region_id"] if c.startswith("N09")}
    if NI_ITL1 not in set(cat_itl["region_id"]) or len(ni_lads) != 11:
        raise ValueError("Northern Ireland units missing from the catalogs")
    rows: list[dict] = []
    labels: dict[str, dict[str, str]] = {}
    for stem, (layer, variable, prefix) in TABLES.items():
        path = RAW / f"{stem}.xlsx"
        cats, lgd = read_sheet(path, "LGD2014", prefix)
        cats2, ni = read_sheet(path, "NI", prefix)
        if cats2 != cats or len(set(cats)) != len(cats):
            raise ValueError(f"{stem}: categories differ between sheets or repeat")
        if {c for c, *_ in lgd} != ni_lads or len(lgd) != 11 or [n for _, n, *_ in ni] != ["Northern Ireland"]:
            raise ValueError(f"{stem}: geography differs from the LGD catalog")
        for code, name, *_ in lgd:
            if name.casefold() != lad_names[code].casefold():
                raise ValueError(f"{stem} {code}: {name!r} != {lad_names[code]!r}")
        ni_total, ni_vals = ni[0][2], ni[0][3]
        for j, (a, b) in enumerate(zip([sum(t for *_, t, _ in lgd), *[sum(v[j] for *_, v in lgd)
                                                                         for j in range(len(cats))]],
                                       [ni_total, *ni_vals])):
            if abs(a - b) > MAX_ABS_DIFF:
                raise ValueError(f"{stem} column {j}: districts {a}, Northern Ireland {b}")
        units = [(code, LAD_LEVEL, LAD_VERSION, total, vals) for code, _, total, vals in sorted(lgd)]
        units.append((NI_ITL1, ITL_LEVEL, ITL_VERSION, ni_total, ni_vals))
        for rid, lvl, bv, total, vals in units:
            if total <= 0 or sum(vals) != total:
                raise ValueError(f"{stem} {rid}: categories add up to {sum(vals)}, total {total}")
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in zip(cats, vals) if v]
        covered = {u[0] for u in units}
        for bv, lvl, ids in ((LAD_VERSION, LAD_LEVEL, cat_lad["region_id"]),
                             (ITL_VERSION, ITL_LEVEL, cat_itl["region_id"])):
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in ids if rid not in covered]
        labels[variable] = {c: c for c in cats}  # published in English
        print(f"{stem} ({variable}): Northern Ireland {ni_total} (districts {sum(t for *_, t, _ in lgd)}), "
              f"{len(cats)} categories")
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    if not have_raw():
        print(f"Missing files in {RAW}; run pipeline/download_nisra_ni_census2001_timeline.py first")
        return 1
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out, lab = args.out_dir / f"{NAME}.csv", args.out_dir / f"{NAME}.labels_en.json"
    df.to_csv(out, index=False)
    lab.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {out} ({len(df)} rows)")
    print(f"Saved: {lab}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
