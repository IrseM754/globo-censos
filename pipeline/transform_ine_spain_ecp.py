"""Spain, INE Continuous Population Statistics (ECP) at 1 January of the newest year -> common format.

Reads   data/raw/espana/ine_ecp/<id>.json and <id>_en.json   (download_ine_spain_ecp.py)
Writes  data/processed/espana_ine_ecp.csv and the .labels_en.json sidecar

Newest official figures (QUESTIONS.md Q58). Two variables, as published, never merged with the Eurostat 2021 census
hub (build_dev_geojson.py gives them the "__national" keys, which the unified modes prefer for Spain):
  citizenship_country  nationality             (tables 56936 Spain, 77019 communities, 77023 provinces)
  country_of_birth     country / place of birth (tables 56937 Spain, 56943 communities, 56948 provinces)

Levels: NUTS 0 (ES) with the detailed tables (about 60 countries plus INE's "other ... " rows), NUTS 2 (autonomous
communities and cities) and NUTS 3 (provinces) with the groups of countries INE publishes there. Categories are the
leaves of INE's own hierarchy (rule 3): the country rows plus the "other countries of ..." rows, "De Oceanía" /
"Oceanía" (not broken down) and "Apátridas"; the parent rows (Total, Extranjera / Extranjero, the EU27_2020, rest of
Europe, Africa, Americas and Asia groups) and the overlapping UE28 groups are not categories. The leaves must add up
exactly to the published total in every region (checked), and the provinces to Spain.

Geography (no list typed by hand): province code -> NUTS 3 from the Eurostat LAU 2024 - NUTS 2024 correspondence
(Spanish LAU codes are INE municipality codes, whose first two digits are the province); a community is matched to
the NUTS 2 region whose provinces add up exactly to its published population. The Balearic Islands (province 07)
and the two Canary provinces (35, 38) are split into island NUTS 3 units that INE does not publish: they get no
NUTS 3 rows, and build_dev_geojson.py shows their communities (ES53, ES70) at the NUTS 3 level instead (FILL_DOWN).
Every other region of the levels used gets an explicit 'no data' row.

English labels: INE's English edition (same series codes); where it leaves a label in Spanish or mislabels it, the
fix is listed in EN_FIXES (geographic group names only).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "espana/ine_ecp"
RAW = schema.RAW_DIR / "espana" / "ine_ecp"
OUT = schema.PROCESSED_DIR / "espana_ine_ecp.csv"
LABELS_OUT = schema.PROCESSED_DIR / "espana_ine_ecp.labels_en.json"
BOUNDARY = "NUTS2024"
# Largest accepted gap (people) between a published total and the sum of its parts: none in the newest figures; the
# older years recalculated by INE (transform_ine_spain_ecp_timeline.py) differ by a few people from rounding.
TOLERANCE = 0.5
LAYER = "culture"
# variable -> (national detailed table, community table, province table)
TABLES = {
    "citizenship_country": (56936, 77019, 77023),
    "country_of_birth": (56937, 56943, 56948),
}
# Metadata variables that are NOT the category (territory, age, sex, concept, data type); the one left is the
# category (its variable name and position differ between tables and rows).
NON_CATEGORY_VARIABLES = {"Total Nacional", "Comunidades y Ciudades Autónomas", "Provincias", "Totales de edad",
                          "Sexo", "Conceptos demógraficos", "Tipo de dato"}
# Parent / overlapping rows of INE's hierarchy (never categories).
PARENTS = {
    "Total", "Extranjera", "Extranjero",
    "País de la UE27_2020 sin España", "País de la UE28 sin España", "UE27_2020 sin España", "UE28 sin España",
    "País de Europa menos UE27_2020", "País de Europa menos UE28", "Europa menos UE27_2020", "Europa menos UE28",
    "De Africa", "África", "De América del Norte", "América del Norte", "De Centro América y Caribe",
    "Centro América y Caribe", "De Sudamérica", "Sudamérica", "De Asia", "Asia",
}
# Group rows that ARE leaves at the community / province level (no country breakdown there).
GROUP_LEAVES = {
    "citizenship_country": ["Española", "País de la UE27_2020 sin España", "País de Europa menos UE27_2020",
                            "De Africa", "De América del Norte", "De Centro América y Caribe", "De Sudamérica",
                            "De Asia", "De Oceanía", "Apátridas"],
    "country_of_birth": ["España", "UE27_2020 sin España", "Europa menos UE27_2020", "África", "América del Norte",
                         "Centro América y Caribe", "Sudamérica", "Asia", "Oceanía"],
}
# Older years (timeline, QUESTIONS.md Q84): INE's recalculated series group Europe by the EU of 28 (with the United
# Kingdom) instead; published as such, never regrouped.
GROUP_LEAVES_EU28 = {
    "citizenship_country": ["Española", "País de la UE28 sin España", "País de Europa menos UE28", "De Africa",
                            "De América del Norte", "De Centro América y Caribe", "De Sudamérica", "De Asia",
                            "De Oceanía", "Apátridas"],
    "country_of_birth": ["España", "UE28 sin España", "Europa menos UE28", "África", "América del Norte",
                         "Centro América y Caribe", "Sudamérica", "Asia", "Oceanía"],
}
EN_FIXES = {
    "País de la UE27_2020 sin España": "Country of the EU-27 (2020) other than Spain",
    "UE27_2020 sin España": "EU-27 (2020) other than Spain",
    "País de Europa menos UE27_2020": "European country outside the EU-27 (2020)",
    "Europa menos UE27_2020": "Europe outside the EU-27 (2020)",
    "País de la UE28 sin España": "Country of the EU-28 other than Spain",
    "UE28 sin España": "EU-28 other than Spain",
    "País de Europa menos UE28": "European country outside the EU-28",
    "Europa menos UE28": "Europe outside the EU-28",
    "De Africa": "Africa", "África": "Africa",
    "De América del Norte": "North America", "América del Norte": "North America",
    "De Centro América y Caribe": "Central America and the Caribbean",
    "Centro América y Caribe": "Central America and the Caribbean",
    "De Sudamérica": "South America", "Sudamérica": "South America",
    "De Asia": "Asia", "Asia": "Asia", "De Oceanía": "Oceania", "Oceanía": "Oceania",
    "Apátridas": "Stateless",
    # INE's English edition labels this row "Other European Union countries", like the EU row above it.
    "Otro país del resto de Europa": "Other countries of the rest of Europe",
    "GHANA": "Ghana",
    "Otros países de Centro América y Caribe": "Other countries of Central America and the Caribbean",
}


def series(table: int, en: bool = False) -> list[dict]:
    return json.loads((RAW / f"{table}{'_en' if en else ''}.json").read_text(encoding="utf-8"))


def cells(table: int) -> tuple[pd.DataFrame, dict[str, str]]:
    """(rows geo_code, geo_name, category, value, year; {Spanish category: English label})."""
    es, en = series(table), {s["COD"]: s for s in series(table, True)}
    rows, labels = [], {}
    for s in es:
        if not s["Data"] or s["Data"][0]["Valor"] is None:
            continue  # groups INE does not fill (UE28 at some levels; UE27_2020 in the years before 2020)
        geo = s["MetaData"][0]  # territory first in every table (Total Nacional / community / province)
        (cat,) = [m for m in s["MetaData"] if m["T3_Variable"] not in NON_CATEGORY_VARIABLES]
        (d,) = s["Data"]
        rows.append(dict(geo=geo["Codigo"], geo_name=geo["Nombre"], category=cat["Nombre"],
                         value=float(d["Valor"]), year=int(d["Anyo"]), date=str(d["Fecha"])[:10]))
        (e,) = [m["Nombre"] for m in en[s["COD"]]["MetaData"] if m["Id"] == cat["Id"]]
        labels[cat["Nombre"]] = EN_FIXES.get(cat["Nombre"], EN_FIXES.get(e, e))
    df = pd.DataFrame(rows)
    if df["date"].nunique() != 1:
        raise ValueError(f"table {table}: several reference dates {sorted(df['date'].unique())}")
    return df, labels


def leaves(df: pd.DataFrame, variable: str, detailed: bool) -> pd.DataFrame:
    cats = set(df["category"])
    keep = (cats - PARENTS) if detailed else set(GROUP_LEAVES[variable])
    if not detailed and not keep <= cats and set(GROUP_LEAVES_EU28[variable]) <= cats:
        keep = set(GROUP_LEAVES_EU28[variable])
    if not detailed and not keep <= cats:
        raise ValueError(f"{variable}: published groups changed, missing {keep - cats}")
    out = df[df["category"].isin(keep)]
    totals = df[df["category"] == "Total"].set_index("geo")["value"]
    sums = out.groupby("geo")["value"].sum()
    bad = (sums - totals.reindex(sums.index)).abs() > TOLERANCE
    if bad.any():
        raise ValueError(f"{variable}: leaves differ from the total in {list(bad[bad].index)[:5]}")
    return out


def geography() -> tuple[dict[str, str], pd.DataFrame]:
    """(province code -> NUTS 3 for provinces that are one NUTS 3 unit, NUTS 2024 catalogue)."""
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("ES_")].copy()
    lau["prov"] = lau["lau_id"].str[3:5]
    per = lau.groupby("prov")["nuts3"].unique()
    prov_nuts3 = {p: n[0] for p, n in per.items() if len(n) == 1}
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    return prov_nuts3, nuts[nuts["boundary_version"] == BOUNDARY]


def transform() -> tuple[pd.DataFrame, dict]:
    prov_nuts3, nuts = geography()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("ES_")]
    prov_nuts2 = dict(zip(lau["lau_id"].str[3:5], lau["nuts3"].str[:4]))
    rows, labels, years = [], {}, set()
    for variable, (t_nat, t_ccaa, t_prov) in TABLES.items():
        labels[variable] = {}
        nat, lab = cells(t_nat)
        labels[variable].update(lab)
        ccaa, lab = cells(t_ccaa)
        labels[variable].update(lab)
        prov, lab = cells(t_prov)
        labels[variable].update(lab)
        years |= set(nat["year"]) | set(ccaa["year"]) | set(prov["year"])
        prov_tot = prov[(prov["category"] == "Total") & (prov["geo"] != "00")].set_index("geo")["value"]
        nat_tot = nat.loc[nat["category"] == "Total", "value"].iloc[0]
        if abs(prov_tot.sum() - nat_tot) > TOLERANCE:
            raise ValueError(f"{variable}: provinces {prov_tot.sum()} != Spain {nat_tot}")
        # communities -> NUTS 2 by equal population (sum of their provinces)
        nuts2_pop = prov_tot.groupby(prov_tot.index.map(prov_nuts2)).sum()
        ccaa_tot = ccaa[(ccaa["category"] == "Total") & (ccaa["geo"] != "00")].set_index("geo")["value"]
        ccaa_nuts2 = {}
        for code, pop in ccaa_tot.items():
            hit = [n for n, p in nuts2_pop.items() if abs(p - pop) <= TOLERANCE]
            if len(hit) != 1:
                raise ValueError(f"{variable}: community {code} ({pop}) matches NUTS 2 {hit}")
            ccaa_nuts2[code] = hit[0]
        if len(set(ccaa_nuts2.values())) != len(ccaa_nuts2):
            raise ValueError(f"{variable}: two communities on one NUTS 2 region")
        parts = [
            (leaves(nat, variable, True), "NUTS0", lambda g: "ES"),
            (leaves(ccaa[ccaa["geo"] != "00"], variable, False), "NUTS2", ccaa_nuts2.get),
            (leaves(prov[prov["geo"] != "00"], variable, False), "NUTS3", prov_nuts3.get),
        ]
        for df, level, rid_of in parts:
            totals = df.groupby("geo")["value"].sum()
            for _, r in df.iterrows():
                rid = rid_of(r["geo"])
                if rid is None or r["value"] <= 0:
                    continue  # island provinces (several NUTS 3 units) and empty cells
                rows.append(dict(region_id=rid, level=level, boundary_version=BOUNDARY, year=int(r["year"]),
                                 layer=LAYER, variable=variable, category=r["category"], value=r["value"],
                                 share=r["value"] / totals[r["geo"]], source_id=SOURCE_ID))
    if len(years) != 1:
        raise ValueError(f"tables of different years: {sorted(years)}")
    (year,) = years
    covered = {(r["level"], r["variable"], r["region_id"]) for r in rows}
    for variable in TABLES:
        for lv in ("NUTS0", "NUTS2", "NUTS3"):
            rows += [dict(region_id=rid, level=lv, boundary_version=BOUNDARY, year=year, layer=LAYER,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in nuts.loc[nuts["level"] == lv, "region_id"] if (lv, variable, rid) not in covered]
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
