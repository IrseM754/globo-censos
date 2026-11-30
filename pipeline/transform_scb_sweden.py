"""Sweden, SCB population by country of birth (regions) and citizenship (country) at 31 December -> common format.

Reads   data/raw/sverige/scb/*.json   (download_scb_sweden.py)
Writes  data/processed/sverige_scb.parquet and the .labels_en.json sidecar

Newest official figures (QUESTIONS.md Q58), from the population register. Names as published in SCB's English
edition of the Statistical Database (the English source is official; rule 3). Three variables, never merged with the
Eurostat 2021 census hub (build_dev_geojson.py gives them the "__national" keys):
  country_of_birth     BE0101E/FolkmRegFlandKCKM: Sweden (NUTS 0), the 21 counties (= NUTS 3), the 290 municipalities
                       (LAU), and the NUTS 2 regions as sums of their counties. SCB groups countries of birth with fewer
                       than 20 people nationally / 10 people in a region into its own "other countries" category
                       (published cells ".." are therefore inside "other countries", never estimated).
  citizenship_country  Sweden only: "Swedish citizenship" (BE0101F/FolkmMedblandHVD) and the foreign citizens by
                       country of citizenship (BE0101F/UtlmedbRCKM), both from the same register at the same date
                       (checked: Swedish + all foreign citizens = the population total). No subtraction.
  foreign_swedish_background  BE0101Q/UtlSvBakgFinCKM: foreign/Swedish background, detailed division (foreign born;
                       born in Sweden with two foreign-born parents; with one; with two parents born in Sweden), same
                       regions as country of birth. Shown in the Ethnicity mode (Sweden publishes no ethnicity),
                       labels as published by SCB with the first letter capitalised.

From 2025 SCB adds a small controlled random noise to every cell (Cell Key Method), so published totals are not
always the sum of their components: shares are computed over the sum of the published categories, and the
published total is checked to be within a small tolerance of that sum.

Geography: municipality codes = LAU 2024 codes SE_xxxx (the 2026 division; checked one to one); county code = the
first two digits, whose NUTS 3 unit comes from the Eurostat LAU 2024 - NUTS 2024 correspondence. Every other region
of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row (as the validator requires).
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "sverige/scb"
RAW = schema.RAW_DIR / "sverige" / "scb"
OUT = schema.PROCESSED_DIR / "sverige_scb.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "sverige_scb.labels_en.json"
LAYER = "culture"
TOTALS = {"TOTfod", "TOT"}
# Largest accepted gap between a published total and the sum of its published (noise-protected) components
# (2025 release: at most 52 people or 0.44 % in any region).
CKM_TOLERANCE = 0.01


def cube(name: str) -> tuple[pd.DataFrame, dict[str, dict[str, str]], int]:
    """json-stat2 cube -> long frame (one column per dimension + value), labels per dimension, year."""
    j = json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))
    dims = j["id"]
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    df = pd.DataFrame(list(itertools.product(*cats)), columns=dims)
    df["value"] = j["value"]
    labels = {d: j["dimension"][d]["category"]["label"] for d in dims}
    (year,) = df["Tid"].unique()
    return df, labels, int(year)


def check_total(where: str, total: float, parts: float) -> None:
    if abs(total - parts) > max(100, CKM_TOLERANCE * total):
        raise ValueError(f"{where}: published total {total} vs sum of categories {parts}")


def birth(lau: pd.DataFrame) -> tuple[list[dict], dict, int]:
    df, labels, year = cube("FolkmRegFlandKCKM")
    lab = {k: v.strip() for k, v in labels["Fodelseregion"].items()}
    wide = df.pivot(index="Region", columns="Fodelseregion", values="value")
    counties = [r for r in wide.index if len(r) == 2 and r != "00"]
    municipalities = [r for r in wide.index if len(r) == 4]
    county_nuts3 = lau.drop_duplicates("county").set_index("county")["nuts3"]
    if lau.groupby("county")["nuts3"].nunique().max() != 1 or set(counties) != set(county_nuts3.index):
        raise ValueError("counties are not one NUTS 3 unit each")
    if set(municipalities) != set(lau.index):
        raise ValueError(f"municipalities differ from LAU 2024: {set(municipalities) ^ set(lau.index)}")
    cols = [c for c in wide.columns if c not in TOTALS]
    for reg in wide.index:
        check_total(f"region {reg}", wide.at[reg, "TOTfod"], wide.loc[reg, cols].fillna(0).sum())
    leaves = wide[cols].fillna(0.0)
    n3 = leaves.loc[counties].set_axis([county_nuts3[c] for c in counties])
    n2 = n3.groupby(n3.index.str[:4]).sum()
    series = [("NUTS0", "NUTS2024", {"SE": leaves.loc["00"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
              ("NUTS3", "NUTS2024", dict(n3.iterrows())),
              ("LAU", "LAU2024", {lau.at[m, "lau_id"]: leaves.loc[m] for m in municipalities})]
    return [("country_of_birth", series, lab)], lab, year


def background(lau: pd.DataFrame) -> tuple[list[dict], dict, int]:
    """Foreign/Swedish background (detailed division) of the whole population, same regions as country of birth."""
    df, labels, year = cube("UtlSvBakgFinCKM")
    lab = {k: v.strip()[:1].upper() + v.strip()[1:] for k, v in labels["UtlBakgrund"].items()}
    wide = df.pivot(index="Region", columns="UtlBakgrund", values="value")
    counties = [r for r in wide.index if len(r) == 2 and r != "00"]
    municipalities = [r for r in wide.index if len(r) == 4]
    county_nuts3 = lau.drop_duplicates("county").set_index("county")["nuts3"]
    if set(municipalities) != set(lau.index) or set(counties) != set(county_nuts3.index):
        raise ValueError("background: regions differ from LAU 2024 / counties")
    cols = [c for c in wide.columns if c != "TotUI"]
    for reg in wide.index:
        check_total(f"background {reg}", wide.at[reg, "TotUI"], wide.loc[reg, cols].fillna(0).sum())
    leaves = wide[cols].fillna(0.0)
    n3 = leaves.loc[counties].set_axis([county_nuts3[c] for c in counties])
    n2 = n3.groupby(n3.index.str[:4]).sum()
    series = [("NUTS0", "NUTS2024", {"SE": leaves.loc["00"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
              ("NUTS3", "NUTS2024", dict(n3.iterrows())),
              ("LAU", "LAU2024", {lau.at[m, "lau_id"]: leaves.loc[m] for m in municipalities})]
    return [("foreign_swedish_background", series, lab)], lab, year


def citizenship() -> tuple[list, dict, int]:
    foreign, flab, y1 = cube("UtlmedbRCKM")
    groups, glab, y2 = cube("FolkmMedblandHVD")
    if y1 != y2:
        raise ValueError(f"citizenship tables of different years: {y1}, {y2}")
    f = foreign.set_index("Medbland")["value"]
    g = groups.set_index("Medborgarskap")["value"]
    if f["TOT"] + g["MSV"] != g["TOT"]:
        raise ValueError(f"Swedish {g['MSV']} + foreign {f['TOT']} != population {g['TOT']}")
    lab = {k: v.strip() for k, v in flab["Medbland"].items()}
    lab["MSV"] = glab["Medborgarskap"]["MSV"].strip().capitalize()   # "Swedish citizenship"
    s = f.drop("TOT").fillna(0.0)
    check_total("foreign citizens", f["TOT"], s.sum())
    s["MSV"] = float(g["MSV"])
    return [("citizenship_country", [("NUTS0", "NUTS2024", {"SE": s})], lab)], lab, y1


def transform() -> tuple[pd.DataFrame, dict]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("SE_")].copy()
    lau["muni"] = lau["lau_id"].str[3:]
    lau["county"] = lau["muni"].str[:2]
    lau = lau.set_index("muni")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    b, _, yb = birth(lau)
    c, _, yc = citizenship()
    g, _, yg = background(lau)
    if not yb == yc == yg:
        raise ValueError(f"country of birth {yb}, citizenship {yc} and background {yg} of different years")
    rows, labels = [], {}
    for variable, levels, lab in b + c + g:
        labels[variable] = {}
        for level, bv, series in levels:
            for rid, s in series.items():
                s = s[s > 0]
                tot = s.sum()
                for code, v in s.items():
                    labels[variable][lab[code]] = lab[code]
                    rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=yb, layer=LAYER,
                                     variable=variable, category=lab[code], value=v, share=v / tot,
                                     source_id=SOURCE_ID))
            have = set(series)
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=yb, layer=LAYER, variable=variable,
                          category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                     for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                     if rid not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["level", "region_id", "variable"]).groupby(["variable", "level"]).size().to_dict(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
