"""Cyprus 2021 census (CYSTAT) -> common format, by district (CYDIST2021).

Files: see data/raw/cyprus/cystat_census2021/SOURCE.md (JSON-stat 2 extracts of CYSTAT-DB PxWeb tables, English).

Modes (rule 3: categories as published, gaps never estimated; Sex = Total, Urban/Rural = Total):
  - culture/country_of_birth      1891210E  country of birth (CYPRUS, 26 EU countries, 39 other countries,
                                            "Other Countries", "NOT STATED")
  - culture/citizenship_country   1891221E  country of citizenship ("CYPRIOTS *", 26 EU, 33 other, "Other
                                            Countries", "NOT STATED"; Cypriots include those who declared Cypriot as
                                            their second citizenship)
  - language/main_language        1891616E  language the respondent stated that s/he speaks best
  - religion/religion             1891632E  religion (Citizenship group = Total): published for the whole country
                                            only, so it is written for Cyprus as a whole (NUTS 0) and not by
                                            district; the footnote mark of "Not recorded/Not stated (3)" is
                                            dropped from the category name
The "... - TOTAL" subtotals (other EU / non-EU countries) and the total are left out; the leaf categories must add
up exactly to the published total of each district, and the five districts to the country total. Zero cells are
left out, as for the other censuses. Shares are over the enumerated population of the district.

The country of birth and citizenship modes share their variable name with the Eurostat census hub (NUTS 3 CY000,
the same census), so build_dev_geojson.py gives them the "__national" suffix: own modes, never merged.

`category` = the label of CYSTAT's English edition, as published (capitals, "*" included); the display label in the
labels_en.json sidecar only normalises capitals, the footnote asterisk and two spellings (EN_FIXES; QUESTIONS.md
Q36).

Geography: CYSTAT district label -> CYDIST2021 unit (transform_boundaries_cyprus_districts.py, built from the
district/community hierarchy of table 1891213E). The unit "Areas without 2021 census figures" (CY_DX: communities
the census table does not list, mainly the area not under the effective control of the Government) gets an
explicit "no data" row in every mode. Year 2021 (census day 1 October 2021).

Writes data/processed/cyprus_cystat_census2021.csv and cyprus_cystat_census2021.labels_en.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_cyprus_districts import (  # noqa: E402
    BOUNDARY_VERSION, LEVEL, NO_FIGURES_ID, district_id, hierarchy)

RAW = schema.RAW_DIR / "cyprus" / "cystat_census2021"
OUT = schema.PROCESSED_DIR / "cyprus_cystat_census2021.csv"
LABELS = OUT.with_name("cyprus_cystat_census2021.labels_en.json")
SOURCE_ID = "cyprus/cystat_census2021"
YEAR = 2021
# table -> (layer, variable, category dimension)
TABLES = {
    "1891210E": ("culture", "country_of_birth", "COUNTRY OF BIRTH"),
    "1891221E": ("culture", "citizenship_country", "CITIZENSHIP"),
    "1891616E": ("language", "main_language", "LANGUAGE (1)"),
}
# tables published for the whole country only (no district dimension): Cyprus as a whole (NUTS 0)
COUNTRY_TABLES = {
    "1891632E": ("religion", "religion", "RELIGION (1)"),
}
# Spelling of a district label in a table -> CYSTAT district name of table 1891213E.
DISTRICT_FIXES = {"Lekfosia": "Lefkosia"}
# CYSTAT English label -> display label (spelling only; capitals are normalised separately; QUESTIONS.md Q36).
EN_FIXES = {
    "CYPRIOTS *": "Cypriots",
    "Ukranian": "Ukrainian",
    "Moldovian": "Moldovan",
}


def load(tid: str) -> dict:
    return json.loads((RAW / f"{tid}.json").read_bytes().decode("utf-8-sig"))


def labels(ds: dict, dim: str) -> list[tuple[str, str]]:
    """[(code, label)] in index order."""
    cat = ds["dimension"][dim]["category"]
    return [(code, cat["label"][code].strip()) for code in sorted(cat["index"], key=cat["index"].get)]


def is_subtotal(label: str) -> bool:
    return label.upper() in {"TOTAL", "TOTAL POPULATION"} or label.upper().endswith(" - TOTAL")


def display(label: str) -> str:
    if label in EN_FIXES:
        return EN_FIXES[label]
    return label.capitalize() if label.isupper() else label


def table(ds: dict, cat_dim: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]], dict]:
    """Districts, categories and {(district code, category code): value} with every other dimension at Total."""
    ids, size = ds["id"], ds["size"]
    if cat_dim not in ids or "DISTRICT" not in ids:
        raise ValueError(f"unexpected dimensions {ids}")
    fixed = {}
    for dim in ids:
        if dim in (cat_dim, "DISTRICT"):
            continue
        first = labels(ds, dim)[0]
        if first[1].lower() != "total":
            raise ValueError(f"{dim}: first value is not the total ({first})")
        fixed[dim] = 0
    status, values = ds.get("status") or {}, ds["value"]
    if isinstance(status, list):
        status = {str(i): s for i, s in enumerate(status) if s}
    districts, cats = labels(ds, "DISTRICT"), labels(ds, cat_dim)
    cells = {}
    for d_i, (d_code, _) in enumerate(districts):
        for c_i, (c_code, _) in enumerate(cats):
            pos = {**fixed, "DISTRICT": d_i, cat_dim: c_i}
            i = 0
            for dim, n in zip(ids, size):
                i = i * n + pos[dim]
            if status.get(str(i)):
                raise ValueError(f"cell {d_code}/{c_code} has status {status[str(i)]!r}")
            v = values[i]
            if not isinstance(v, (int, float)) or v < 0:
                raise ValueError(f"cell {d_code}/{c_code}: unexpected value {v!r}")
            cells[d_code, c_code] = float(v)
    return districts, cats, cells


def footnote_free(label: str) -> str:
    """Category label without its trailing footnote mark, e.g. "Not recorded/Not stated (3)"."""
    return re.sub(r"\s*\(\d+\)$", "", label)


def country_table(ds: dict, cat_dim: str) -> tuple[list[tuple[str, str]], dict]:
    """Categories and {category code: value} of a whole-country table, every other dimension at Total."""
    ids, size = ds["id"], ds["size"]
    if cat_dim not in ids:
        raise ValueError(f"unexpected dimensions {ids}")
    for dim in ids:
        if dim != cat_dim and labels(ds, dim)[0][1].lower() != "total":
            raise ValueError(f"{dim}: first value is not the total")
    status, values = ds.get("status") or {}, ds["value"]
    if isinstance(status, list):
        status = {str(i): s for i, s in enumerate(status) if s}
    cats, cells = labels(ds, cat_dim), {}
    for c_i, (code, _) in enumerate(cats):
        i = 0
        for dim, n in zip(ids, size):
            i = i * n + (c_i if dim == cat_dim else 0)
        v = values[i]
        if status.get(str(i)) or not isinstance(v, (int, float)) or v < 0:
            raise ValueError(f"cell {code}: unexpected value {v!r} / status {status.get(str(i))!r}")
        cells[code] = float(v)
    return cats, cells


def row(rid: str, layer: str, variable: str, category: str, value, share) -> dict:
    return {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def country_row(layer: str, variable: str, category: str, value, share) -> dict:
    """Cyprus as a whole (NUTS 0, government-controlled area): the published all-districts figure."""
    return {"region_id": "CY", "level": "NUTS0", "boundary_version": "NUTS2024", "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def country_gaps(modes) -> list[dict]:
    """'no data' rows for the other countries of the NUTS 0 catalogue (validator coverage), one per (layer, variable)."""
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    return [country_row(layer, variable, schema.NO_DATA_CATEGORY, None, None) | {"region_id": rid}
            for layer, variable in modes for rid in reg.loc[reg["level"] == "NUTS0", "region_id"] if rid != "CY"]


def main() -> int:
    if not all((RAW / f"{t}.json").is_file() for t in [*TABLES, *COUNTRY_TABLES, "1891213E"]):
        print(f"Missing extracts in {RAW}; run pipeline/download_cystat_cyprus.py first")
        return 1
    unit = {v["name"]: district_id(code) for code, v in hierarchy(RAW / "1891213E.json").items()}
    out: list[dict] = []
    sidecar: dict[str, dict[str, str]] = {}

    for tid, (layer, variable, cat_dim) in TABLES.items():
        districts, cats, cells = table(load(tid), cat_dim)
        if districts[0][1].lower() != "total" or not is_subtotal(cats[0][1]):
            raise ValueError(f"{tid}: first district / category is not the total")
        names = {code: DISTRICT_FIXES.get(name, name) for code, name in districts[1:]}
        if set(names.values()) != set(unit):
            raise ValueError(f"{tid}: districts {sorted(names.values())} != {sorted(unit)}")
        leaves = [(c, name) for c, name in cats[1:] if not is_subtotal(name)]
        sidecar[variable] = {name: display(name) for _, name in leaves}
        total_code = cats[0][0]
        country = cells[districts[0][0], total_code]
        sums = 0.0
        for d_code, name in names.items():
            total = cells[d_code, total_code]
            if total <= 0:
                raise ValueError(f"{tid}, {name}: empty total")
            items = [(cname, cells[d_code, c]) for c, cname in leaves if cells[d_code, c] > 0]
            if sum(v for _, v in items) != total:
                raise ValueError(f"{tid}, {name}: categories add up to {sum(v for _, v in items)}, total {total}")
            sums += total
            out += [row(unit[name], layer, variable, cname, v, v / total) for cname, v in items]
        check_subtotals(tid, cats, cells, list(names))
        if sums != country:
            raise ValueError(f"{tid}: districts add up to {sums}, Cyprus {country}")
        # Cyprus as a whole (NUTS 0): the published "Total" row of the district dimension.
        items = [(cname, cells[districts[0][0], c]) for c, cname in leaves if cells[districts[0][0], c] > 0]
        if sum(v for _, v in items) != country:
            raise ValueError(f"{tid}, Cyprus: categories add up to {sum(v for _, v in items)}, total {country}")
        out += [country_row(layer, variable, cname, v, v / country) for cname, v in items]
        out.append(row(NO_FIGURES_ID, layer, variable, schema.NO_DATA_CATEGORY, None, None))
        print(f"{tid} ({variable}): Cyprus {country:.0f}, {len(leaves)} categories")

    for tid, (layer, variable, cat_dim) in COUNTRY_TABLES.items():
        cats, cells = country_table(load(tid), cat_dim)
        if not is_subtotal(cats[0][1]):
            raise ValueError(f"{tid}: first category is not the total")
        country = cells[cats[0][0]]
        leaves = [(c, footnote_free(name)) for c, name in cats[1:]]
        items = [(name, cells[c]) for c, name in leaves if cells[c] > 0]
        if sum(v for _, v in items) != country:
            raise ValueError(f"{tid}: categories add up to {sum(v for _, v in items)}, total {country}")
        sidecar[variable] = {name: display(name) for _, name in leaves}
        out += [country_row(layer, variable, name, v, v / country) for name, v in items]
        print(f"{tid} ({variable}): Cyprus {country:.0f}, {len(leaves)} categories")

    out += country_gaps([(layer, variable) for layer, variable, _ in [*TABLES.values(), *COUNTRY_TABLES.values()]])
    df = pd.DataFrame(out, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS.write_text(json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    print(f"Saved: {LABELS}")
    return 0


def check_subtotals(tid: str, cats: list[tuple[str, str]], cells: dict, district_codes: list[str]) -> None:
    """Each "... - TOTAL" subtotal equals the categories that follow it up to the next subtotal or a category
    that belongs to no group ("Other Countries" and "NOT STATED" close the non-EU group only if they fit)."""
    subs = [i for i, (_, name) in enumerate(cats) if i > 0 and is_subtotal(name)]
    for k, i in enumerate(subs):
        end = subs[k + 1] if k + 1 < len(subs) else len(cats)
        for d in district_codes:
            want = cells[d, cats[i][0]]
            members = [cells[d, cats[j][0]] for j in range(i + 1, end)]
            # the last group may be followed by ungrouped categories: accept the longest prefix that matches
            acc, ok = 0.0, False
            for v in members:
                acc += v
                if acc == want:
                    ok = True
            if not ok:
                raise ValueError(f"{tid}: subtotal {cats[i][1]!r} does not match its categories in district {d}")


if __name__ == "__main__":
    sys.exit(main())
