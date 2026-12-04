"""Georgia 2014 census (Geostat) -> common format, older year for the timeline (QUESTIONS.md Q84; retired as the
newest source by the 2024 census in commit 1848091 and brought back under a _timeline source id),
by first-level unit (9 regions, Tbilisi, Adjara).

Files: see data/raw/georgia/geostat_census2014_timeline/SOURCE.md (JSON-stat extracts of three PxWeb tables, en + ka).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity        table 17 (ethnicity; Urban/Rural = Total)
  - language/mother_tongue   table 20 (native languages; fluency in Georgian = Total)
  - religion/religion        table 22 (religion; Urban/Rural = Total)
  - culture/country_of_birth and culture/citizenship_country   tables 24 and 26 (Sex = Both sexes, Age = Total),
    published for the whole country only: Georgia, the listed countries and "Other", "Not stated" (and "Dual
    citizenship", "Stateless" in table 26). The group "Foreign countries" / "Other countries" is checked to equal
    the sum of its countries and is not a category. Written for "GE" at the country level only.
"Refusal" and "Not stated" are published categories and are kept as such. Cells of 10 or fewer persons are
published as "..." (JSON-stat status, value null): their sum is shown as the explicit residual
"Not published (10 or fewer persons)" = published total − published categories (QUESTIONS.md Q16 = B; never
split among the hidden categories). ".." with a null value is an empty cell (the transform fails if a ".." cell
of the regions used carries a value or if a "..." cell does). Shares are over the published total of the region.
Zero cells are left out, as for the other censuses.

`category` = the Georgian label (edition `ka`, Geostat's original wording); the English label of the `en` edition
goes to the labels_en.json sidecar for build_categories.py (both editions must have the same codes), lightly
normalised in EN_FIXES (demonym spelling, capitalisation, apostrophe; QUESTIONS.md Q34).

Geography: Geostat region label (en) -> COD-AB P-code of data/boundaries/GEADM2019
(transform_boundaries_georgia_regions.CENSUS_NAMES). Abkhazia and the Provisional Administration (Tskhinvali region),
not enumerated by the 2014 census, get an explicit "no data" row in every mode. The published GEORGIA row (the
enumerated territory, without suppressed cells; the 11 regions are checked to add up to it) -> "GE" at level NUTS0
on GEADM2024 (drawn at the Countries level), with Abkhazia and the Tskhinvali region as "no data" there too; these
rows go to georgia_geostat_census2014_timeline_country.csv (their "no data" rows would repeat the keys of the region
level). Year 2014 (census day 5 November 2014).

Writes data/processed/georgia_geostat_census2014_timeline.csv, georgia_geostat_census2014_timeline_country.csv and
the labels_en.json sidecar of each (same content).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_georgia_regions import (  # noqa: E402
    BOUNDARY_VERSION, CENSUS_NAMES, COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION, LEVEL, NOT_ENUMERATED)

RAW = schema.RAW_DIR / "georgia" / "geostat_census2014_timeline"
OUT = schema.PROCESSED_DIR / "georgia_geostat_census2014_timeline.csv"
OUT_COUNTRY = schema.PROCESSED_DIR / "georgia_geostat_census2014_timeline_country.csv"
LABELS = OUT.with_name("georgia_geostat_census2014_timeline.labels_en.json")
SOURCE_ID = "georgia/geostat_census2014_timeline"
YEAR = 2014
NOT_PUBLISHED = "Not published (10 or fewer persons)"
COUNTRY_LABEL = "GEORGIA"
# Geostat English label -> display label (spelling only; QUESTIONS.md Q34).
EN_FIXES = {
    "Azerbaijanians": "Azerbaijanis",
    "Belorussia": "Belarus",
    "Azerbaijanian": "Azerbaijani",
    "Armenian apostolic": "Armenian Apostolic",
    "Jehovah’s Witnesses": "Jehovah's Witnesses",
}

# table id -> (layer, variable, code of the dimension fixed to its "Total" value)
TABLES = {
    "17": ("culture", "ethnicity", "Urban/Rural"),
    "20": ("language", "mother_tongue", "fluently speak Georgian language"),
    "22": ("religion", "religion", "Urban/Rural"),
}


# whole-country tables (folder "International Migration"; Sex = Both sexes, Age = Total): id -> (layer, variable)
COUNTRY_TABLES = {
    "24": ("culture", "country_of_birth"),
    "26": ("culture", "citizenship_country"),
}
AMONG_THEM = "among them:"


def load(tid: str, lang: str) -> dict:
    return json.loads((RAW / f"{tid}.{lang}.json").read_text(encoding="utf-8-sig"))["dataset"]


def labels(ds: dict, dim: str) -> list[tuple[str, str]]:
    """[(code, label)] in index order."""
    cat = ds["dimension"][dim]["category"]
    idx = sorted(cat["index"].items(), key=lambda kv: kv[1])
    return [(code, cat["label"][code].strip()) for code, _ in idx]


def cube(ds: dict, fixed_dim: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]], dict]:
    """Regions, categories and {(region index, category index): (value, status)} at the 'Total' of fixed_dim."""
    ids, size = ds["dimension"]["id"], ds["dimension"]["size"]
    if len(ids) != 3 or ids[0] != "Regions" or ids[1] != fixed_dim:
        raise ValueError(f"unexpected dimensions {ids}")
    fixed = labels(ds, fixed_dim)
    if fixed[0][0] != "0":
        raise ValueError(f"{fixed_dim}: first value is not the total")
    status, values = ds.get("status", {}), ds["value"]
    cells = {}
    for r in range(size[0]):
        for c in range(size[2]):
            i = r * size[1] * size[2] + c  # fixed_dim index 0 = Total
            cells[r, c] = (values[i], status.get(str(i), ""))
    return labels(ds, "Regions"), labels(ds, ids[2]), cells


def row(rid: str, layer: str, variable: str, category: str, value, share,
        level: str = LEVEL, version: str = BOUNDARY_VERSION) -> dict:
    return {"region_id": rid, "level": level, "boundary_version": version, "year": YEAR, "layer": layer,
            "variable": variable, "category": category, "value": value, "share": share, "source_id": SOURCE_ID}


def country_items(tid: str) -> tuple[float, list[tuple[str, str, float]]]:
    """Published total and [(Georgian label, English label, value)] of a whole-country table.

    Rows as published: Total, Georgia, the group of the foreign countries, the header "among them:", the countries
    of that group (the last one "Other ..."), then the remaining categories and a footnote row. The group must equal
    the sum of its countries and is not an item; header and footnote carry no figure.
    """
    en, ka = load(tid, "en"), load(tid, "ka")
    ids, size = en["dimension"]["id"], en["dimension"]["size"]
    if len(ids) != 3 or ids[1:] != ["Sex", "Age"] or ka["dimension"]["id"] != ids or en["value"] != ka["value"]:
        raise ValueError(f"table {tid}: unexpected dimensions {ids} or editions differ")
    if labels(en, "Sex")[0][1] != "Both sexes" or labels(en, "Age")[0][1] != "Total":
        raise ValueError(f"table {tid}: first sex / age is not the total")
    cats_en, cats_ka = labels(en, ids[0]), labels(ka, ids[0])
    if [c for c, _ in cats_en] != [c for c, _ in cats_ka] or cats_en[0][1] != "Total":
        raise ValueError(f"table {tid}: categories differ between editions or no total")
    step, status = size[1] * size[2], en.get("status", {})
    rows = []
    for i, ((_, name_en), (_, name_ka)) in enumerate(zip(cats_en, cats_ka)):
        v, st = en["value"][i * step], status.get(str(i * step), "")
        if v is None and st == "..":
            rows.append((name_ka, name_en, None))          # header "among them:" and the footnote row
        elif st or not isinstance(v, (int, float)) or v < 0:
            raise ValueError(f"table {tid}, {name_en}: unexpected cell {v!r} {st!r}")
        else:
            rows.append((name_ka, name_en, float(v)))
    total = rows[0][2]
    (header,) = [i for i, r in enumerate(rows) if r[1] == AMONG_THEM]
    if rows[header][2] is not None or rows[-1][2] is not None or any(r[2] is None for r in rows[1:header]):
        raise ValueError(f"table {tid}: unexpected layout")
    group, members, acc = rows[header - 1][2], [], 0.0
    for r in rows[header + 1:-1]:
        if acc == group:
            break
        members.append(r)
        acc += r[2]
    if acc != group or not members[-1][1].startswith("Other"):
        raise ValueError(f"table {tid}: the countries do not add up to their group ({acc} != {group})")
    items = rows[1:header - 1] + members + rows[header + 1 + len(members):-1]
    if sum(v for _, _, v in items) != total:
        raise ValueError(f"table {tid}: items add up to {sum(v for _, _, v in items)}, total {total}")
    return total, items


def have_raw() -> bool:
    return all((RAW / f"{t}.{lang}.json").is_file() for t in [*TABLES, *COUNTRY_TABLES] for lang in ("en", "ka"))


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    """Long-format rows and the English labels sidecar {variable: {Georgian label: English label}}."""
    pcode = {name: code for code, name in CENSUS_NAMES.items()}
    out: list[dict] = []
    sidecar: dict[str, dict[str, str]] = {}

    for tid, (layer, variable, fixed_dim) in TABLES.items():
        en, ka = load(tid, "en"), load(tid, "ka")
        regions, cats_en, cells = cube(en, fixed_dim)
        regions_ka, cats_ka, cells_ka = cube(ka, fixed_dim)
        if [c for c, _ in cats_en] != [c for c, _ in cats_ka] or cells != cells_ka:
            raise ValueError(f"table {tid}: the en and ka editions differ")
        if cats_en[0][0] != "0":
            raise ValueError(f"table {tid}: first category is not the total")
        sidecar[variable] = {k: EN_FIXES.get(e, e) for (_, k), (_, e) in zip(cats_ka[1:], cats_en[1:])}
        sidecar[variable][NOT_PUBLISHED] = NOT_PUBLISHED

        used = {r: name for r, (_, name) in enumerate(regions) if name in pcode or name == COUNTRY_LABEL}
        if set(used.values()) != set(pcode) | {COUNTRY_LABEL}:
            raise ValueError(f"table {tid}: regions {sorted(set(pcode) - set(used.values()))} missing")
        sums = None
        for r, name in used.items():
            total, st = cells[r, 0]
            if st or not isinstance(total, (int, float)) or total <= 0:
                raise ValueError(f"table {tid}, {name}: total not published")
            items, hidden = [], False
            for c in range(1, len(cats_ka)):
                v, st = cells[r, c]
                if st == "...":
                    if v is not None:
                        raise ValueError(f"table {tid}, {name}: suppressed cell with a value")
                    hidden = True
                elif st == "..":
                    if v is not None:
                        raise ValueError(f"table {tid}, {name}: empty cell with a value")
                elif st or not isinstance(v, (int, float)):
                    raise ValueError(f"table {tid}, {name}: unexpected cell {v!r} {st!r}")
                elif v > 0:
                    items.append((cats_ka[c][1], float(v)))
            residual = total - sum(v for _, v in items)
            if residual < 0 or (residual > 0 and not hidden) or (hidden and residual > 10 * len(cats_ka)):
                raise ValueError(f"table {tid}, {name}: categories do not add up to the total ({residual})")
            if residual > 0:
                items.append((NOT_PUBLISHED, float(residual)))
            if name == COUNTRY_LABEL:
                if hidden:
                    raise ValueError(f"table {tid}: suppressed cells in the country row")
                out += [row(COUNTRY_ID, layer, variable, cat, v, v / total, COUNTRY_LEVEL, COUNTRY_VERSION)
                        for cat, v in items]
                continue
            sums = (sums or 0) + total
            out += [row(pcode[name], layer, variable, cat, v, v / total) for cat, v in items]
        country_total = cells[next(r for r, n in used.items() if n == COUNTRY_LABEL), 0][0]
        if sums != country_total:
            raise ValueError(f"table {tid}: regions add up to {sums}, Georgia {country_total}")
        out += [row(code, layer, variable, schema.NO_DATA_CATEGORY, None, None) for code in sorted(NOT_ENUMERATED)]
        out += [row(code, layer, variable, schema.NO_DATA_CATEGORY, None, None, COUNTRY_LEVEL, COUNTRY_VERSION)
                for code in sorted(NOT_ENUMERATED)]
        print(f"table {tid} ({variable}): Georgia {country_total:.0f}, {len(cats_ka) - 1} categories")

    for tid, (layer, variable) in COUNTRY_TABLES.items():
        total, items = country_items(tid)
        names = [k for k, _, _ in items]
        if len(set(names)) != len(names):
            raise ValueError(f"table {tid}: repeated category names {names}")
        sidecar[variable] = {k: EN_FIXES.get(e, e) for k, e, _ in items}
        out += [row(COUNTRY_ID, layer, variable, k, v, v / total, COUNTRY_LEVEL, COUNTRY_VERSION)
                for k, _, v in items if v > 0]
        out += [row(code, layer, variable, schema.NO_DATA_CATEGORY, None, None, COUNTRY_LEVEL, COUNTRY_VERSION)
                for code in sorted(NOT_ENUMERATED)]
        print(f"table {tid} ({variable}): Georgia {total:.0f}, {len(items)} categories")

    return pd.DataFrame(out, columns=schema.COLUMNS), sidecar


def main() -> int:
    if not have_raw():
        print(f"Missing extracts in {RAW}; run pipeline/download_geostat_georgia_census2014_timeline.py first")
        return 1
    df, sidecar = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    country = df["level"] == COUNTRY_LEVEL
    df[~country].to_csv(OUT, index=False)
    df[country].to_csv(OUT_COUNTRY, index=False)
    print(f"Saved: {OUT_COUNTRY} ({int(country.sum())} rows)")
    # the same sidecar next to each file: build_categories.py looks for it by the file name, and country of birth
    # and citizenship only exist in the country file
    for path in (LABELS, OUT_COUNTRY.with_suffix(".labels_en.json")):
        path.write_text(json.dumps(sidecar, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({int((~country).sum())} rows, {df.loc[~country, 'region_id'].nunique()} regions)")
    print(f"Saved: {LABELS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
