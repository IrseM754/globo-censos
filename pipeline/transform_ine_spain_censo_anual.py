"""Spain, INE annual Population Census by municipality (newest year) -> common format.

Reads   data/raw/espana/ine_censo_anual/<id>_total_<year>.csv.gz and <id>_categories_<es|en>.json
        (download_ine_spain_censo_anual.py)
Writes  data/processed/espana_ine_censo_anual.parquet and the .labels_en.json sidecar

Newest official figures for Spain's municipalities (QUESTIONS.md Q58), municipal level (LAU 2024) only; the country,
communities and provinces keep the ECP tables (transform_ine_spain_ecp.py), so the two sources never overlap:
  citizenship_country  nationality, INE's "main nationalities" list   (table 66323)
  country_of_birth     country of birth, INE's "main countries" list  (table 66322)
Same variable names as the ECP file, so build_dev_geojson.py shows both in the same modes, each level with its own
source and year.

The CSV is UTF-8 (with BOM) although the server declares ISO-8859-15. Category names are the table's value names
from the API, which match the CSV except one row (CSV_NAMES). Categories are every published row except "Total" (rule 3): Spanish nationality / Spain, the listed countries, INE's
"Otros países de ..." rows, "Oceanía" and (nationality) "Apátridas"; they must add up exactly to the published total
in every municipality (checked), and the municipalities to their province and to Spain. Zero cells are dropped.
Municipality codes are INE's five-digit codes, which are the Spanish LAU 2024 codes (ES_<code>); every LAU 2024
municipality must be published (checked). Every other LAU 2024 region gets an explicit 'no data' row.

English labels: INE's English edition of the same value ids; the ECP fixes (transform_ine_spain_ecp.EN_FIXES) apply
where INE leaves a label in Spanish or mislabels it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_ine_spain_ecp import EN_FIXES  # noqa: E402

SOURCE_ID = "espana/ine_censo_anual"
RAW = schema.RAW_DIR / "espana" / "ine_censo_anual"
OUT = schema.PROCESSED_DIR / "espana_ine_censo_anual.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "espana_ine_censo_anual.labels_en.json"
BOUNDARY = "LAU2024"
LEVEL = "LAU"
LAYER = "culture"
TABLES = {"citizenship_country": 66323, "country_of_birth": 66322}
# The CSV of table 66323 names the Spanish-nationality row "España"; the table's own value (API, id 21386) is
# "Española", the name the ECP tables use too: the category keeps the table's value name.
CSV_NAMES = {"citizenship_country": {"España": "Española"}}
# INE's English edition of these tables mislabels this row "Other South African countries".
EXTRA_FIXES = {"Otros países de Sudamérica": "Other South American countries"}


def read_table(table: int) -> tuple[pd.DataFrame, int]:
    (path,) = RAW.glob(f"{table}_total_*.csv.gz")
    # The server declares ISO-8859-15, but the bytes are UTF-8 with a BOM.
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    df.columns = ["nation", "province", "municipality", "sex", "category", "year", "value"]
    if set(df["sex"]) != {"Total"} or df["year"].nunique() != 1:
        raise ValueError(f"table {table}: expected one year and sex Total only")
    if (df["value"] == "").any():
        raise ValueError(f"table {table}: {int((df['value'] == '').sum())} empty cells")
    df["value"] = df["value"].str.replace(".", "", regex=False).astype(float)
    return df, int(df["year"].iloc[0])


def labels_en(table: int) -> dict[str, str]:
    es = json.loads((RAW / f"{table}_categories_es.json").read_text(encoding="utf-8"))
    en = {v["Id"]: v["Nombre"].strip() for v in json.loads(
        (RAW / f"{table}_categories_en.json").read_text(encoding="utf-8"))}
    out = {}
    for v in es:
        name, e = v["Nombre"].strip(), en[v["Id"]]
        out[name] = EXTRA_FIXES.get(name, EN_FIXES.get(name, EN_FIXES.get(e, e)))
    return out


def municipal_leaves(df: pd.DataFrame, variable: str) -> pd.DataFrame:
    """Wide municipality x category table (leaves only), checked against the published totals."""
    df = df.copy()
    df["geo"] = df["municipality"].where(df["municipality"] != "", df["province"]).where(
        (df["municipality"] != "") | (df["province"] != ""), "00")
    df["geo"] = df["geo"].str.split(" ", n=1).str[0]
    wide = df.pivot(index="geo", columns="category", values="value")
    if "Total" not in wide.columns:
        raise ValueError(f"{variable}: no Total row")
    leaves = wide.drop(columns="Total")
    diff = (leaves.sum(axis=1) - wide["Total"]).abs()
    if (diff > 0.5).any():
        raise ValueError(f"{variable}: categories differ from the total in {list(diff[diff > 0.5].index)[:5]}")
    munis = leaves[leaves.index.str.len() == 5]
    provs = leaves[leaves.index.str.len() == 2].drop(index="00")
    by_prov = munis.groupby(munis.index.str[:2]).sum()
    if ((by_prov - provs.reindex(by_prov.index)).abs() > 0.5).any().any() or set(by_prov.index) != set(provs.index):
        raise ValueError(f"{variable}: municipalities do not add up to their provinces")
    if ((munis.sum() - leaves.loc["00"]).abs() > 0.5).any():
        raise ValueError(f"{variable}: municipalities do not add up to Spain")
    return munis


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(cat.loc[cat["boundary_version"] == BOUNDARY, "region_id"])
    es_lau = {r for r in lau_ids if r.startswith("ES_")}
    rows, labels, years = [], {}, set()
    for variable, table in TABLES.items():
        df, year = read_table(table)
        df["category"] = df["category"].replace(CSV_NAMES.get(variable, {}))
        years.add(year)
        munis = municipal_leaves(df, variable)
        ids = {f"ES_{m}" for m in munis.index}
        if ids != es_lau:
            raise ValueError(f"{variable}: municipalities differ from LAU 2024: missing {sorted(es_lau - ids)[:5]}, "
                             f"extra {sorted(ids - es_lau)[:5]}")
        lab = labels_en(table)
        unknown = set(munis.columns) ^ (set(lab) - {"Total"})
        if unknown:
            raise ValueError(f"{variable}: categories of the CSV and of the API differ: {unknown}")
        labels[variable] = {c: lab[c] for c in munis.columns}
        long = munis.stack().rename("value").reset_index()
        long.columns = ["geo", "category", "value"]
        totals = long.groupby("geo")["value"].transform("sum")
        long["share"] = long["value"] / totals
        long = long[long["value"] > 0]
        rows.append(pd.DataFrame(dict(region_id="ES_" + long["geo"], level=LEVEL, boundary_version=BOUNDARY,
                                      year=year, layer=LAYER, variable=variable, category=long["category"],
                                      value=long["value"], share=long["share"], source_id=SOURCE_ID)))
        rest = sorted(lau_ids - ids)
        rows.append(pd.DataFrame(dict(region_id=rest, level=LEVEL, boundary_version=BOUNDARY, year=year,
                                      layer=LAYER, variable=variable, category=schema.NO_DATA_CATEGORY,
                                      value=float("nan"), share=float("nan"), source_id=SOURCE_ID)))
    if len(years) != 1:
        raise ValueError(f"tables of different years: {sorted(years)}")
    return schema.coerce(pd.concat(rows, ignore_index=True)[schema.COLUMNS]), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; municipalities",
          d.groupby("variable")["region_id"].nunique().to_dict(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
