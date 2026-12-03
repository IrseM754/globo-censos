"""Northern Ireland Census 2011 key statistics (NISRA) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/uk/nisra_census2011_timeline/census-2011-ks2*ni.xlsx   (download_nisra_ni_census2011_timeline.py)
Writes  data/processed/uk_nisra_census2011_timeline.csv and the .labels_en.json sidecar

The 2011 counterparts of the modes of transform_nisra_ni.py (Census 2021), same layers and variables:
  KS201NI Ethnic group                        -> culture/ethnicity        (12)
  KS204NI Country of birth                    -> culture/country_of_birth (8)
  KS206NI Passports held (classification 2)   -> culture/passports_held   (8; one answer per person, as the 2021
                                                 MS-A20; classification 1, KS205NI, counts every passport held)
  KS207NI Main language                       -> language/main_language   (13; usual residents aged 3 and over)
  KS211NI Religion                            -> religion/religion        (8; religion, not "religion or religion
                                                 brought up in", as the 2021 MS-B19)
Labels: the count columns as published, without the table's variable prefix ("Ethnic group: White" -> "White",
the categories listed on each Cover_sheet), the universe suffix of KS207NI (": Aged 3+ years") and "[note n]"
markers; the percentage columns ("... (%)") are not used. In every row the categories add up exactly to the
published total, and the 11 districts add up exactly to Northern Ireland, column by column (both checked);
share = value / total. Zeros not written.

Geography: sheet LGD2014 = the 11 Local Government Districts in use since 2015 (N09000001-N09000011, the same codes
and names as UKLAD2023 / local_authority; checked). NISRA published these 2011 figures on 30 January 2014 by
aggregating its Small Area statistics with an official Small Area -> new district look-up (guidance note cited in
SOURCE.md); they are NISRA's figures, nothing is re-estimated here. The 26 pre-2015 districts (sheet LGD) do not
match today's geometry and are not used. Sheet NI (N92000002) -> UKITL2021 / ITL1 TLN. Every other UK local
authority and ITL1 region -> 'no data' in this source.

Nation level (QUESTIONS.md Q122, uk_nation.py): the Northern Ireland (TLN) ITL1 rows, already the published whole-nation
figures, re-coded to the ONS country code (UKCTRY2023 / nation); the other nations -> 'no data'.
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
import uk_nation  # noqa: E402

SOURCE_ID = "uk/nisra_census2011_timeline"
RAW = schema.RAW_DIR / "uk" / "nisra_census2011_timeline"
OUT = schema.PROCESSED_DIR / "uk_nisra_census2011_timeline.csv"
LABELS = schema.PROCESSED_DIR / "uk_nisra_census2011_timeline.labels_en.json"
YEAR = 2011
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
NI_CODE, NI_ITL1 = "N92000002", "TLN"
AGE3 = ": Aged 3+ years"
# file stem -> (layer, variable, published total label, variable prefix of the count columns)
TABLES = {
    "census-2011-ks201ni": ("culture", "ethnicity", "All usual residents", "Ethnic group: "),
    "census-2011-ks204ni": ("culture", "country_of_birth", "All usual residents", "Country of birth: "),
    "census-2011-ks206ni": ("culture", "passports_held", "All usual residents", "Passports held: "),
    "census-2011-ks207ni": ("language", "main_language", "All usual residents: Aged 3+ years", "Main language: "),
    "census-2011-ks211ni": ("religion", "religion", "All usual residents", "Religion: "),
}


def have_raw() -> bool:
    return all((RAW / f"{s}.xlsx").is_file() for s in TABLES)


def clean(s) -> str:
    return " ".join(re.sub(r"\[notes?\s[^\]]*\]", " ", str(s)).split())


def read_sheet(path: Path, sheet: str, total_label: str, prefix: str
               ) -> tuple[list[str], list[tuple[str, str, int, list[int]]]]:
    """(categories, [(code, name, total, counts)]) of a key statistics sheet."""
    rows = list(openpyxl.load_workbook(path, read_only=True)[sheet].iter_rows(values_only=True))
    h = next(i for i, r in enumerate(rows) if r and len(r) > 1 and str(r[1] or "").strip().lower().endswith("code"))
    header = [clean(c) for c in rows[h] if c is not None]
    if header[2] != total_label:
        raise ValueError(f"{path.name}/{sheet}: total {header[2]!r}, expected {total_label!r}")
    count_cols = [c for c in header[3:] if not c.endswith("(%)")]
    if [c for c in header[3:] if c.endswith("(%)")] != [f"{c} (%)" for c in count_cols]:
        raise ValueError(f"{path.name}/{sheet}: counts and percentages differ")
    cats = []
    for c in count_cols:
        if not c.startswith(prefix):
            raise ValueError(f"{path.name}/{sheet}: column {c!r} without prefix {prefix!r}")
        c = c[len(prefix):]
        if total_label.endswith(AGE3):
            if not c.endswith(AGE3):
                raise ValueError(f"{path.name}/{sheet}: column {c!r} without {AGE3!r}")
            c = c[:-len(AGE3)]
        cats.append(c)
    n = 3 + len(cats)
    out = []
    for r in rows[h + 1:]:
        if not r or r[0] is None:
            break
        code, total, vals = str(r[1]).strip(), r[2], list(r[3:n])
        if not all(isinstance(v, int) for v in [total, *vals]):
            raise ValueError(f"{path.name}/{sheet} {code}: non-integer cell")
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
    for stem, (layer, variable, total_label, prefix) in TABLES.items():
        path = RAW / f"{stem}.xlsx"
        cats, lgd = read_sheet(path, "LGD2014", total_label, prefix)
        cats2, ni = read_sheet(path, "NI", total_label, prefix)
        if cats2 != cats or len(set(cats)) != len(cats):
            raise ValueError(f"{stem}: categories differ between sheets or repeat")
        if {c for c, *_ in lgd} != ni_lads or len(lgd) != 11 or [c for c, *_ in ni] != [NI_CODE]:
            raise ValueError(f"{stem}: geography codes differ from the LGD catalog")
        for code, name, *_ in lgd:
            if name.casefold() != lad_names[code].casefold():
                raise ValueError(f"{stem} {code}: {name!r} != {lad_names[code]!r}")
        ni_total, ni_vals = ni[0][2], ni[0][3]
        if sum(t for *_, t, _ in lgd) != ni_total or \
                [sum(v[j] for *_, v in lgd) for j in range(len(cats))] != ni_vals:
            raise ValueError(f"{stem}: districts do not add up to Northern Ireland")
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
        print(f"{stem} ({variable}): Northern Ireland {ni_total}, {len(cats)} categories")
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True), labels


def main() -> int:
    if not have_raw():
        print(f"Missing files in {RAW}; run pipeline/download_nisra_ni_census2011_timeline.py first")
        return 1
    df, labels = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows)")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
