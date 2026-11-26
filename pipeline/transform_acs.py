"""ACS 5-year (raw Table-Based Summary File) -> common long format (data/processed/).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_acs.py [B03002 ...]   (no args: all configured tables)

Reads data/raw/eeuu/acs5_2024/{acsdt5y2024-<table>.dat, ACS20245YR_Table_Shells.txt}
Writes data/processed/eeuu_acs5_<table>.{csv,parquet} with the county and state levels (Q3).

Categories are the table leaves under the name published by the Census (rule 3),
prefixed by the chain of parent branches exactly as published. Nothing is grouped.
Geometry regions without data (empty or zero total) -> category 'no data'.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

YEAR = 2024
RAW = schema.RAW_DIR / "eeuu" / f"acs5_{YEAR}"
BOUNDARY_VERSION = "CB2024"
SOURCE_ID = f"eeuu/acs5_{YEAR}"
LEVELS = {"county": "0500000US", "state": "0400000US"}  # GEO_ID prefix
TOTAL = 1

# table -> configuration. "leaves": explicit list of leaf variables, or "auto" (every row whose
# next row is not deeper). "fmt": csv|parquet (parquet for large tables).
TABLES = {
    "B03002": {
        "layer": "culture",
        "variable": "race_hispanic_origin",
        # non-Hispanic by race (003-009, 009 not broken down) + Hispanic/Latino (012, total not broken down)
        "leaves": [3, 4, 5, 6, 7, 8, 9, 12],
        "fmt": "csv",
    },
    "B04006": {
        # Ancestry: a person may report up to two; B04006_001 is the total population and
        # the leaves sum to MORE than that (responses, not people) -> share = responses / sum of
        # published responses (sums to 1). The `value` figures are the published ones, untouched.
        "layer": "culture",
        "variable": "ancestry",
        "share_base": "leaf_sum",
        "leaves": "auto",
        "fmt": "parquet",
    },
    "B05006": {
        # Foreign-born population by country of birth (universe: foreign-born only;
        # U.S.-born people are not in the table). In small counties the published leaves
        # do not sum exactly to B05006_001 (ACS sampling/control noise) -> share = value /
        # sum of published leaves; `value` untouched.
        "layer": "culture",
        "share_base": "leaf_sum",
        "variable": "foreign_born_place_of_birth",
        "leaves": "auto",
        "fmt": "parquet",
    },
    "B05012_B05006": {
        # Place of birth on the same scale as Europe's country of birth (user request 2026-11-26,
        # PROGRESS S1): the published "Native" row of B05012 (Nativity in the United States) plus
        # the countries of birth of B05006, both from the same ACS 5-year release and both with the
        # total population as universe (B05012_003 Foreign-born = B05006_001). Nothing is derived
        # or subtracted; share = value / (Native + sum of the published B05006 leaves), so shares
        # are of the whole population, as in Eurostat's table. Main variable of the US birthplace
        # mode; B05006 alone (foreign-born only) stays as a variant.
        "layer": "culture",
        "variable": "nativity_place_of_birth",
        "share_base": "leaf_sum",
        "parts": [("B05012", [2]), ("B05006", "auto")],
        "fmt": "parquet",
    },
    "C16001": {
        # Language spoken at home, population aged 5+. Categories = published level-1 rows
        # (each language/language group with its total); the breakdown by English proficiency
        # (level 2) is omitted because it is not a language. Nothing is grouped.
        # B16001 (more detailed, ~40 languages) only has state-level data: counties are
        # empty, which is why C16001 is used (it covers county and state).
        "layer": "language",
        "variable": "language_at_home",
        "leaves": [2, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36],
        "fmt": "csv",
    },
    "B05001": {
        # Citizenship status (nativity and citizenship status). NOT nationality by country: the
        # Census does not publish citizenship by country at county/state level (B05002/B05007
        # only cover the foreign-born). Exhaustive partition of the total population.
        "layer": "culture",
        "variable": "citizenship",
        "leaves": "auto",
        "fmt": "csv",
    },
}


def load_labels(table: str) -> dict[int, tuple[str, int]]:
    """num -> (label, indentation) from Table_Shells."""
    out = {}
    with open(RAW / f"ACS{YEAR}5YR_Table_Shells.txt", encoding="utf-8") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("|")
            if parts[0] == table:
                out[int(parts[3].split("_")[1])] = (parts[4], int(parts[2]))
    return out


def auto_leaves(labels: dict[int, tuple[str, int]]) -> list[int]:
    nums = sorted(labels)
    return [n for i, n in enumerate(nums)
            if n != TOTAL and (i + 1 == len(nums) or labels[nums[i + 1]][1] <= labels[n][1])]


def category_names(labels: dict[int, tuple[str, int]], leaves: list[int]) -> dict[int, str]:
    """Published label prefixed by the chain of parent branches (as published)."""
    names = {}
    for n in leaves:
        label, indent = labels[n]
        chain = [label.rstrip(":")]
        want = indent - 1
        for m in range(n - 1, 0, -1):
            if want >= 1 and labels[m][1] == want:
                chain.append(labels[m][0].rstrip(":"))
                want -= 1
        names[n] = ": ".join(reversed(chain))
    return names


def read_part(table: str, leaves_cfg) -> tuple[pd.DataFrame, list[str], dict[str, str], str]:
    """Raw columns of one table: (frame with GEO_ID, total and leaf columns, leaf columns, names, total column)."""
    labels = load_labels(table)
    leaves = auto_leaves(labels) if leaves_cfg == "auto" else leaves_cfg
    names = category_names(labels, leaves)
    assert len(set(names.values())) == len(leaves), "duplicate category names"
    tcol = f"{table}_E{TOTAL:03d}"
    lcols = [f"{table}_E{n:03d}" for n in leaves]
    raw = pd.read_csv(RAW / f"acsdt5y{YEAR}-{table.lower()}.dat", sep="|", dtype=str,
                      usecols=["GEO_ID", tcol] + lcols)
    return raw, lcols, {f"{table}_E{n:03d}": names[n] for n in leaves}, tcol


def transform(table: str) -> pd.DataFrame:
    cfg = TABLES[table]
    parts = cfg.get("parts") or [(table, cfg["leaves"])]
    raw, lcols, colnames, tcol = None, [], {}, None
    for t, leaves_cfg in parts:
        r, lc, cn, tc = read_part(t, leaves_cfg)
        if raw is None:
            raw, tcol = r, tc
        else:
            raw = raw.merge(r.drop(columns=[tc]), on="GEO_ID", how="outer")
        lcols += lc
        colnames.update(cn)
    assert len(set(colnames.values())) == len(colnames), "duplicate category names across tables"
    frames = []
    for level, prefix in LEVELS.items():
        sub = raw[raw["GEO_ID"].str.startswith(prefix)].copy()
        sub["region_id"] = sub["GEO_ID"].str[len(prefix):]
        catalog = pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.regions.csv", dtype=str)
        valid = set(catalog["region_id"])
        extra = (~sub["region_id"].isin(valid)).sum()
        if extra:
            print(f"  warning: {extra} {level} regions outside catalog {BOUNDARY_VERSION} dropped")
        sub = sub[sub["region_id"].isin(valid)].reset_index(drop=True)
        if cfg.get("share_base") == "leaf_sum":
            total = sub[lcols].apply(pd.to_numeric, errors="coerce").sum(axis=1, min_count=1)
        else:
            total = pd.to_numeric(sub[tcol], errors="coerce")
        ok = total.notna() & (total > 0)
        wide = sub.loc[ok, ["region_id"] + lcols].copy()
        wide.columns = ["region_id"] + [colnames[c] for c in lcols]
        long = wide.melt(id_vars="region_id", var_name="category", value_name="value")
        long["value"] = pd.to_numeric(long["value"], errors="coerce")
        long["share"] = long["value"] / long["region_id"].map(dict(zip(sub.loc[ok, "region_id"], total[ok])))
        nodata_ids = sorted(valid - set(sub.loc[ok, "region_id"]))
        nodata = pd.DataFrame({"region_id": nodata_ids, "category": schema.NO_DATA_CATEGORY,
                               "value": float("nan"), "share": float("nan")})
        part = pd.concat([long, nodata], ignore_index=True)
        part["level"] = level
        part["boundary_version"] = BOUNDARY_VERSION
        part["year"] = YEAR
        part["layer"] = cfg["layer"]
        part["variable"] = cfg["variable"]
        part["source_id"] = SOURCE_ID
        frames.append(part)
    return pd.concat(frames, ignore_index=True)[schema.COLUMNS]


def main(argv: list[str]) -> int:
    schema.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for table in argv or list(TABLES):
        df = transform(table)
        out = schema.PROCESSED_DIR / f"eeuu_acs5_{table}.{TABLES[table]['fmt']}"
        if out.suffix == ".parquet":
            schema.coerce(df).to_parquet(out, index=False)
        else:
            df.to_csv(out, index=False)
        print(f"Saved: {out} ({len(df)} rows, {df['region_id'].nunique()} regions, "
              f"{out.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
