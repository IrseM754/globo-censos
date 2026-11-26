"""Iceland, Hagstofa population by citizenship and by country of birth at 1 January -> common format.

Reads   data/raw/island/hagstofa/*.json   (download_hagstofa_iceland.py)
Writes  data/processed/island_hagstofa.csv and the .labels_en.json sidecar

Newest official figures (QUESTIONS.md Q58), from the National Registry, names as published in Statistics Iceland's
English edition (rule 3). Two variables, never merged with the Eurostat 2021 census hub (build_dev_geojson.py gives
them the "__national" keys):
  citizenship_country  table MAN04203
  country_of_birth     table MAN12104
Every published category is a leaf (checked: the categories add up exactly to the published total everywhere).

Levels: Iceland (NUTS 0 and its single NUTS 2 region IS00) and the two NUTS 3 regions as exact sums of their
municipalities (there are no Icelandic municipalities in the LAU 2024 geometry): IS001 Höfuðborgarsvæði (capital
region) = the municipalities whose Statistics Iceland number starts with 0 or 1 (the capital-region block of the
national municipality numbering), IS002 Landsbyggð = all the others. Checked against Eurostat's population of the two
regions on 1 January 2025 (data/processed/population, same split within a few per cent of growth). Every other region
of the NUTS 2024 catalogue gets an explicit 'no data' row.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "island/hagstofa"
RAW = schema.RAW_DIR / "island" / "hagstofa"
OUT = schema.PROCESSED_DIR / "island_hagstofa.csv"
LABELS_OUT = schema.PROCESSED_DIR / "island_hagstofa.labels_en.json"
POPULATION = schema.PROCESSED_DIR / "population" / "europa_eurostat_demo_r_pjanaggr3.csv"
LAYER = "culture"
TABLES = {"citizenship_country": "MAN04203", "country_of_birth": "MAN12104"}
CAPITAL_PREFIXES = ("0", "1")


def cube(table: str) -> tuple[pd.DataFrame, dict[str, str], str, int]:
    """(region x category frame without the total column, labels, total code, year)."""
    j = json.loads((RAW / f"{table}.json").read_text(encoding="utf-8"))
    dims = j["id"]
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    df = pd.DataFrame(list(itertools.product(*cats)), columns=dims)
    df["value"] = j["value"]
    reg, cat = dims[0], dims[1]
    time_dim = next(d for d in dims if j["dimension"][d].get("extension", {}).get("time") or d == dims[-1])
    (year,) = df[time_dim].unique()
    labels = {k: v.strip() for k, v in j["dimension"][cat]["category"]["label"].items()}
    wide = df.pivot(index=reg, columns=cat, values="value").fillna(0.0)
    (total,) = [c for c in wide.columns if labels[c].lower() == "total"]
    leaves = wide.drop(columns=total)
    if (leaves.sum(axis=1) - wide[total]).abs().max() > 0.5:
        raise ValueError(f"{table}: categories do not add up to the total")
    return leaves, labels, total, int(year)


def check_split(n3: pd.DataFrame) -> None:
    if not POPULATION.is_file():
        return
    pop = pd.read_csv(POPULATION, dtype={"region_id": str}).set_index("region_id")["population"]
    for rid, s in n3.iterrows():
        if rid in pop.index and abs(s.sum() / pop[rid] - 1) > 0.05:
            raise ValueError(f"{rid}: {s.sum()} people here vs {pop[rid]} in Eurostat's population")


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts[nuts["boundary_version"] == "NUTS2024"]
    rows, labels, years = [], {}, set()
    for variable, table in TABLES.items():
        leaves, lab, _, year = cube(table)
        years.add(year)
        munis = [r for r in leaves.index if r != "IS"]
        region = ["IS001" if m.startswith(CAPITAL_PREFIXES) else "IS002" for m in munis]
        n3 = leaves.loc[munis].groupby(region).sum()
        if (n3.sum() - leaves.loc["IS"]).abs().max() > 0.5:
            raise ValueError(f"{table}: municipalities do not add up to Iceland")
        check_split(n3)
        levels = [("NUTS0", {"IS": leaves.loc["IS"]}), ("NUTS2", {"IS00": leaves.loc["IS"]}),
                  ("NUTS3", dict(n3.iterrows()))]
        labels[variable] = {}
        for level, series in levels:
            for rid, s in series.items():
                s = s[s > 0]
                tot = s.sum()
                for code, v in s.items():
                    labels[variable][lab[code]] = lab[code]
                    rows.append(dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year,
                                     layer=LAYER, variable=variable, category=lab[code], value=v, share=v / tot,
                                     source_id=SOURCE_ID))
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=LAYER,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in nuts.loc[nuts["level"] == level, "region_id"] if rid not in series]
    if len(years) != 1:
        raise ValueError(f"tables of different years: {sorted(years)}")
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
