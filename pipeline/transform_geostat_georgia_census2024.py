"""Georgia 2024 census (Geostat) -> common format, by first-level unit (9 regions, Tbilisi, Adjara) and by
self-governed unit (cities and municipalities).

Files: see data/raw/georgia/geostat_census2024/SOURCE.md (three workbooks, English `.en` and Georgian `.ka`
editions). Population as of 14 November 2024. The census supersedes the 2014 census (Q48: the most recent official
figure wins) with the same modes and variable keys, so the 2014 pipeline was retired (it stays in the git history).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity        table 4 (nationality/ethnicity; "Both sexes" block)
  - language/mother_tongue   table 5 (native language; the first block, before the knowledge of Georgian)
  - religion/religion        table 6 (religion; "Both sexes" block)
"Other", "Refusal", "None" and "Not stated" are published categories and are kept as such. Every cell is
published (no suppression in the 2024 tables): the transform checks that the categories add up exactly to the
total of each unit and that the regions add up to Georgia. Shares are over the published total. Zero cells are
left out, as for the other censuses.

`category` = the Georgian label (edition `ka`, Geostat's original wording); the English label of the `en` edition
goes to the labels_en.json sidecar for build_categories.py, lightly normalised as for 2014 (EN_FIXES, Q34). Both
editions must carry the same figures (checked).

Geography: the workbooks list regions followed by their self-governed units (cities and municipalities).
  - First-level rows: matched by their English label to the COD-AB P-codes of data/boundaries/GEADM2019
    (transform_boundaries_georgia_regions.CENSUS_NAMES; the 2024 tables write "Adjara A.R."). Abkhazia and the
    Tskhinvali region (not enumerated: "occupied territories" in the table notes) get an explicit "no data" row in
    every mode.
  - Self-governed units (the rows after each region; Tbilisi has none): matched by their English label ("C. Batumi",
    "Keda Municipality" -> "Batumi", "Keda"; MUNI_FIXES for spelling) to the 63 units of data/boundaries/GEMUN2019
    (transform_boundaries_georgia_municipalities), level municipality; each unit must belong to the region it is
    listed under, every unit of the geometry must appear once, and the units of each region must add up exactly to
    the region in every category.
  - Country: the published "Georgia" row (the enumerated territory; checked to be the sum of the regions) -> "GE" at
    level NUTS0 on GEADM2024 (drawn at the Countries level), with Abkhazia and the Tskhinvali region as "no data"
    there too. These rows go to georgia_geostat_census2024_country.csv (their "no data" rows would repeat the keys of
    the region level).
Year 2024.

Writes data/processed/georgia_geostat_census2024.csv, georgia_geostat_census2024_country.csv and
georgia_geostat_census2024.labels_en.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_georgia_regions import (  # noqa: E402
    BOUNDARY_VERSION, CENSUS_NAMES, COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION, LEVEL, NOT_ENUMERATED)
import transform_boundaries_georgia_municipalities as tbm  # noqa: E402

RAW = schema.RAW_DIR / "georgia" / "geostat_census2024"
OUT = schema.PROCESSED_DIR / "georgia_geostat_census2024.csv"
OUT_COUNTRY = schema.PROCESSED_DIR / "georgia_geostat_census2024_country.csv"
LABELS = OUT.with_name("georgia_geostat_census2024.labels_en.json")
SOURCE_ID = "georgia/geostat_census2024"
YEAR = 2024
COUNTRY_LABEL = "Georgia"
HEADER_ROW, FIRST_ROW = 7, 8      # 1-based: category labels, first data row (Georgia)
TOTAL_COL = 2                     # 1-based column of the unit total
# English region label of the 2024 tables -> P-code
REGION_LABELS = {**{name: code for code, name in CENSUS_NAMES.items()}, "Adjara A.R.": "GE15"}
del REGION_LABELS["Autonomous Republic of Adjara"]
# census spelling of a self-governed unit -> COD-AB English name
MUNI_FIXES = {"Sighnagi": "Sighnaghi"}
MUNI_CATALOG = schema.BOUNDARIES_DIR / f"{tbm.BOUNDARY_VERSION}.geojson"
# Geostat English label -> display label (spelling only; QUESTIONS.md Q34, as for 2014).
EN_FIXES = {
    "Azerbaijanians": "Azerbaijanis",
    "Azerbaijanian": "Azerbaijani",
    "Armenian apostolic": "Armenian Apostolic",
    "Jehovah’s Witnesses": "Jehovah's Witnesses",
}
# file stem -> (layer, variable, number of category columns after the total)
TABLES = {
    "4_nationality": ("culture", "ethnicity", 13),
    "5_native_language": ("language", "mother_tongue", 8),
    "6_religion": ("religion", "religion", 10),
}


def text(v) -> str:
    return " ".join(str(v or "").split())


def read(stem: str, lang: str, ncat: int) -> tuple[list[str], dict[str, list[int]]]:
    """Category labels and {unit label: [total, categories...]} for every data row of the first block."""
    ws = openpyxl.load_workbook(RAW / f"{stem}.{lang}.xlsx", data_only=True).active
    cats = [text(ws.cell(HEADER_ROW, TOTAL_COL + 1 + i).value) for i in range(ncat)]
    if not all(cats) or ws.cell(HEADER_ROW, TOTAL_COL + 1 + ncat).value is not None:
        raise ValueError(f"{stem}.{lang}: unexpected header {cats}")
    rows = {}
    for r in range(FIRST_ROW, ws.max_row + 1):
        name = text(ws.cell(r, 1).value)
        vals = [ws.cell(r, TOTAL_COL + i).value for i in range(ncat + 1)]
        if not name or vals[0] is None:
            continue
        if not all(isinstance(v, int) and v >= 0 for v in vals):
            raise ValueError(f"{stem}.{lang}, {name}: unexpected cells {vals}")
        rows[name] = vals
    return cats, rows


def row(rid: str, layer: str, variable: str, category: str, value, share,
        level: str = LEVEL, version: str = BOUNDARY_VERSION) -> dict:
    return {"region_id": rid, "level": level, "boundary_version": version, "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def muni_name(label: str) -> str:
    """English census label of a self-governed unit -> COD-AB English name."""
    name = label.removeprefix("C. ").removesuffix(" Municipality")
    return MUNI_FIXES.get(name, name)


def municipal_units() -> dict[str, tuple[str, str]]:
    """{COD-AB English name: (P-code, region P-code)} of data/boundaries/GEMUN2019."""
    feats = json.loads(MUNI_CATALOG.read_text(encoding="utf-8"))["features"]
    out = {f["properties"]["name_en"]: (f["properties"]["region_id"], f["properties"]["region"]) for f in feats}
    if len(out) != len(feats):
        raise ValueError(f"{MUNI_CATALOG.name}: duplicate English names")
    return out


def split_municipalities(stem: str, rows: dict[str, list[int]], units: dict[str, tuple[str, str]]) -> dict[str, list[int]]:
    """{unit P-code: [total, categories...]} of the rows listed after each region; checked against the regions."""
    out: dict[str, list[int]] = {}
    by_region: dict[str, list[list[int]]] = {}
    region = None
    for name, vals in rows.items():
        if name == COUNTRY_LABEL:
            continue
        if name in REGION_LABELS:
            region = REGION_LABELS[name]
            continue
        if region is None or muni_name(name) not in units:
            raise ValueError(f"{stem}: unknown self-governed unit {name!r}")
        code, parent = units[muni_name(name)]
        if parent != region or code in out:
            raise ValueError(f"{stem}: {name!r} listed under {region}, geometry says {parent} (or repeated)")
        out[code] = vals
        by_region.setdefault(region, []).append(vals)
    if set(out) != {c for c, _ in units.values()}:
        raise ValueError(f"{stem}: units without census row: {sorted({c for c, _ in units.values()} - set(out))}")
    for name, code in REGION_LABELS.items():
        if code in by_region and [sum(col) for col in zip(*by_region[code])] != rows[name]:
            raise ValueError(f"{stem}: the units of {name} do not add up to the region")
    return out


def main() -> int:
    if not all((RAW / f"{s}.{lang}.xlsx").is_file() for s in TABLES for lang in ("en", "ka")):
        print(f"Missing workbooks in {RAW}; run pipeline/download_geostat_georgia_census2024.py first")
        return 1
    if not MUNI_CATALOG.is_file():
        print(f"Missing {MUNI_CATALOG}; run pipeline/transform_boundaries_georgia_municipalities.py first")
        return 1
    units = municipal_units()
    out: list[dict] = []
    country_rows: list[dict] = []
    sidecar: dict[str, dict[str, str]] = {}
    for stem, (layer, variable, ncat) in TABLES.items():
        cats_en, rows_en = read(stem, "en", ncat)
        cats_ka, rows_ka = read(stem, "ka", ncat)
        if list(rows_en.values()) != list(rows_ka.values()):
            raise ValueError(f"{stem}: the en and ka editions differ")
        sidecar[variable] = {k: EN_FIXES.get(e, e) for k, e in zip(cats_ka, cats_en)}
        for name, vals in rows_en.items():
            if sum(vals[1:]) != vals[0]:
                raise ValueError(f"{stem}, {name}: categories add up to {sum(vals[1:])}, total {vals[0]}")
        if set(REGION_LABELS) - set(rows_en) or COUNTRY_LABEL not in rows_en:
            raise ValueError(f"{stem}: regions {sorted(set(REGION_LABELS) - set(rows_en))} missing")
        regions = {name: rows_en[name] for name in REGION_LABELS}
        country = rows_en[COUNTRY_LABEL]
        if [sum(col) for col in zip(*regions.values())] != country:
            raise ValueError(f"{stem}: the regions do not add up to Georgia")
        for name, vals in regions.items():
            total = vals[0]
            out += [row(REGION_LABELS[name], layer, variable, cat, float(v), v / total)
                    for cat, v in zip(cats_ka, vals[1:]) if v > 0]
        out += [row(code, layer, variable, schema.NO_DATA_CATEGORY, None, None) for code in sorted(NOT_ENUMERATED)]
        country_rows += [row(COUNTRY_ID, layer, variable, cat, float(v), v / country[0], COUNTRY_LEVEL, COUNTRY_VERSION)
                         for cat, v in zip(cats_ka, country[1:]) if v > 0]
        country_rows += [row(code, layer, variable, schema.NO_DATA_CATEGORY, None, None, COUNTRY_LEVEL, COUNTRY_VERSION)
                         for code in sorted(NOT_ENUMERATED)]
        munis = split_municipalities(stem, rows_en, units)
        for code, vals in munis.items():
            out += [row(code, layer, variable, cat, float(v), v / vals[0], tbm.LEVEL, tbm.BOUNDARY_VERSION)
                    for cat, v in zip(cats_ka, vals[1:]) if v > 0]
        print(f"{stem} ({variable}): Georgia {country[0]}, {ncat} categories, {len(munis)} self-governed units")

    df = pd.DataFrame(out, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    pd.DataFrame(country_rows, columns=schema.COLUMNS).to_csv(OUT_COUNTRY, index=False)
    print(f"Saved: {OUT_COUNTRY} ({len(country_rows)} rows)")
    LABELS.write_text(json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
