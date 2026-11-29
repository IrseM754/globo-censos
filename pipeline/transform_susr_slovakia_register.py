"""Slovakia permanently resident population by citizenship and by country of birth on 31 December (population
balance cubes om7003rr / om7001rr of the Statistical Office of the Slovak Republic, STATdata) -> common format.

Reads   data/raw/slovensko/susr_register/<cube>_{EN,SK}.zip   (download_susr_slovakia_register.py)
Writes  data/processed/slovensko_susr_register.csv and the .labels_en.json sidecar

QUESTIONS.md Q48: the newest official figure wins where it is published. The cubes are published for the country,
the NUTS 2 regions, the kraje (= NUTS 3) and the okresy; the okresy (LAU 1) are not on the map, so the transform
keeps NUTS 0 SK, NUTS 2 and NUTS 3 (NUTS 2024 codes, as published). The city/urban/rural aggregates (`SK_CAP`,
`SK0422_0425`, `URBN`, `RURN`) are dropped. Citizenship and country of birth by country are also published by the
Eurostat census hub (NUTS 2021), so build_dev_geojson.py gives them the "__national" suffix (own modes, never
merged); the 2021 census keeps ethnicity, mother tongue and religion (the nationality cube om7002rr publishes only
the total).

Categories: `category` = Slovak label as published (lang=SK); English label of the same code from the English
edition (lang=EN) -> sidecar. STATdata's English edition uses the long official names ("Federal Republic of Germany",
"Hellenic Republic (NUTS 2006)"...); QUESTIONS.md Q56 = B: the sidecar shows instead the short English name Eurostat
publishes for the same ISO code (dimension `citizen` of data/raw/europa/eurostat_migr_pop1ctz, EL/UK for GR/GB,
Eurostat's footnote asterisk dropped), "Palestine" for PS as in the rest of the map, and STATdata's own English name
where Eurostat has no label for the code. The Slovak original stays the stored category. The "Total" row (code TOTAL) is not a category; the countries must add up exactly to
it in every territory, and the kraje to the country (checked). Countries with 0 people are dropped. Shares =
value / published total. Every other region of the levels used gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "slovensko/susr_register"
RAW = schema.RAW_DIR / "slovensko" / "susr_register"
OUT = schema.PROCESSED_DIR / "slovensko_susr_register.csv"
LABELS_OUT = schema.PROCESSED_DIR / "slovensko_susr_register.labels_en.json"
LAYER = "culture"
CUBES = {"om7003rr": "citizenship_country", "om7001rr": "country_of_birth"}
INDICATOR = "U_OM_0005"  # permanently resident population on 31 December
TOTAL = "TOTAL"
BOUNDARY = "NUTS2024"
EUROSTAT_LABELS = schema.RAW_DIR / "europa" / "eurostat_migr_pop1ctz" / "migr_pop1ctz.json"
EUROSTAT_CODE = {"GR": "EL", "GB": "UK"}       # ISO 3166 -> Eurostat country code
SHORT_NAME_OVERRIDES = {"PS": "Palestine"}     # Q56: as the rest of the map names it


def short_names() -> dict[str, str]:
    """Eurostat English country names by Eurostat code (dimension `citizen`)."""
    j = json.loads(EUROSTAT_LABELS.read_text(encoding="utf-8"))
    return {k: v.rstrip("*").strip() for k, v in j["dimension"]["citizen"]["category"]["label"].items()}


def short_en(code, published: str, names: dict[str, str]) -> str:
    """Short English name of an ISO country code (Q56), else the name STATdata publishes."""
    if not isinstance(code, str):
        return published
    return SHORT_NAME_OVERRIDES.get(code) or names.get(EUROSTAT_CODE.get(code, code)) or published


def level_of(code: str) -> str | None:
    """NUTS level of a STATdata territory code, None for okresy and aggregates."""
    if code == "SK0":
        return "NUTS0"
    if code.startswith("SK0") and code[3:].isdigit() and len(code) == 4:
        return "NUTS2"
    if code.startswith("SK0") and code[3:].isdigit() and len(code) == 5:
        return "NUTS3"
    return None


def region_id(code: str) -> str:
    return "SK" if code == "SK0" else code


def load(cube: str, lang: str) -> pd.DataFrame:
    with zipfile.ZipFile(RAW / f"{cube}_{lang}.zip") as z:
        d = pd.read_csv(z.open(f"{cube}_CSV_{lang}.csv"), dtype=str, keep_default_na=False)
    d = d.rename(columns={"hodnota": "value"})  # value column name in the Slovak edition
    if set(d["e_indic_code"]) != {INDICATOR} or set(d["e_sex_code"]) != {"TOTAL"} or d["e_year_code"].nunique() != 1:
        raise ValueError(f"{cube} {lang}: unexpected indicator/sex/year values")
    d["value"] = pd.to_numeric(d["value"])
    return d


def cube_table(cube: str) -> tuple[int, pd.DataFrame]:
    """(year, rows with territory code, country code, Slovak label, English label, value)."""
    sk, en = load(cube, "SK"), load(cube, "EN")
    key = ["e_nuts14_code", "e_country_code"]
    if sk.duplicated(key).any():
        raise ValueError(f"{cube}: duplicate territory x country cells")
    m = sk.merge(en[key + ["e_country", "value"]], on=key, suffixes=("", "_en"), validate="1:1")
    if len(m) != len(sk) or len(m) != len(en) or (m["value"] != m["value_en"]).any():
        raise ValueError(f"{cube}: English and Slovak editions differ")
    return int(sk["e_year_code"].iloc[0]), m.rename(columns={"e_country": "cat", "e_country_en": "cat_en"})


def transform() -> tuple[pd.DataFrame, dict]:
    rows, labels, year = [], {}, None
    names = short_names()
    for cube, variable in CUBES.items():
        y, m = cube_table(cube)
        if year not in (None, y):
            raise ValueError("cubes have different years")
        year = y
        totals = m[m["e_country_code"] == TOTAL].set_index("e_nuts14_code")["value"]
        cats = m[m["e_country_code"] != TOTAL]
        sums = cats.groupby("e_nuts14_code")["value"].sum()
        bad = (sums - totals).abs() > 0
        if bad.any():
            raise ValueError(f"{cube}: countries do not add up to the total in {list(bad[bad].index)[:5]}")
        kraje = [c for c in totals.index if level_of(c) == "NUTS3"]
        if len(kraje) != 8 or totals[kraje].sum() != totals["SK0"]:
            raise ValueError(f"{cube}: the kraje do not add up to the country")
        labels[variable] = {}
        for code, g in cats.groupby("e_nuts14_code"):
            lv = level_of(code)
            if lv is None:
                continue
            for _, r in g[g["value"] > 0].iterrows():
                labels[variable][r["cat"]] = short_en(r["e_country_code"], r["cat_en"], names)
                rows.append(dict(region_id=region_id(code), level=lv, boundary_version=BOUNDARY, year=y,
                                 layer=LAYER, variable=variable, category=r["cat"], value=r["value"],
                                 share=r["value"] / totals[code], source_id=SOURCE_ID))
    # Every other region of the levels used is an explicit 'no data' (validate.py: full catalogue coverage).
    covered = {r["region_id"] for r in rows}
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    for variable in CUBES.values():
        for lv in ("NUTS0", "NUTS2", "NUTS3"):
            rows += [dict(region_id=rid, level=lv, boundary_version=BOUNDARY, year=year, layer=LAYER,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in nuts.loc[(nuts["level"] == lv) & (nuts["boundary_version"] == BOUNDARY), "region_id"]
                     if rid not in covered]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions", d["region_id"].nunique(),
          "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
