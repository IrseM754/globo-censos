"""Italy, ISTAT resident population by citizenship and by country of birth on 1 January (RCS) -> common format.

Reads   data/raw/italia/istat_rcs/Dati_RCS_{cittadinanza,nascita}_<year>.zip and situas_paesi_esteri_<year>.json
        (download_istat_rcs.py)
Writes  data/processed/italia_istat_rcs.parquet and the .labels_en.json sidecar

Newest official figures (QUESTIONS.md Q58): the WHOLE resident population (Italian citizens included, not only
foreigners) from the municipal registers made consistent with the permanent census, so shares are over the
population of each region without any subtraction. Two variables, never merged with the Eurostat 2021 census hub
(build_dev_geojson.py gives them the "__national" keys):
  citizenship_country   single country of citizenship, plus «Apolide» (stateless)
  country_of_birth      single country of birth

Categories keep ISTAT's Italian names as published (rule 3); the English labels are the official English names
ISTAT publishes for the same country codes in SITUAS (report 466). «Apolide» has no SITUAS code (999): its English
label is the literal translation "Stateless".

Geography (checked by the script, never reallocated):
  NUTS 0   the published "IT" row.
  NUTS 3   the 107 published province rows; every province's municipalities lie in exactly one NUTS 2024 unit of
           the Eurostat LAU 2024 - NUTS 2024 correspondence, which gives the province -> NUTS 3 mapping (one to one).
  NUTS 2   sums of their NUTS 3 units (Trentino-Alto Adige is two NUTS 2 units, the two autonomous provinces).
  LAU      the published municipalities whose ISTAT code is a LAU 2024 code. Municipalities created by mergers after
           the LAU 2024 reference date have no LAU 2024 polygon, and the municipalities they absorbed have no data
           of their own any more: both stay out ('no data' on the map), never split or reassigned.
The published province, macro-area and Italy rows are checked against the sums of their municipalities. Every other
region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row (as the validator requires).
"""
from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "italia/istat_rcs"
RAW = schema.RAW_DIR / "italia" / "istat_rcs"
OUT = schema.PROCESSED_DIR / "italia_istat_rcs.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "italia_istat_rcs.labels_en.json"
LAYER = "culture"
KINDS = {"cittadinanza": "citizenship_country", "nascita": "country_of_birth"}
STATELESS = (999, "Apolide", "Stateless")


def newest_year() -> int:
    years = [{int(m) for f in RAW.glob(f"Dati_RCS_{k}_*.zip") for m in re.findall(r"_(\d{4})\.zip$", f.name)}
             for k in KINDS]
    common = set.intersection(*years)
    if not common:
        raise FileNotFoundError(f"no RCS year with both files in {RAW}")
    return max(common)


def read_kind(kind: str, year: int) -> pd.DataFrame:
    """One RCS file -> frame with columns territory, code (country), name (country), value."""
    with zipfile.ZipFile(RAW / f"Dati_RCS_{kind}_{year}.zip") as z:
        (member,) = z.namelist()
        df = pd.read_csv(io.BytesIO(z.read(member)), sep=";", dtype={"Codice Istat": str})
    if set(df["Anno"]) != {year}:
        raise ValueError(f"{kind}: unexpected years {set(df['Anno'])}")
    code = next(c for c in df.columns if c.startswith("Codice stato"))
    name = next(c for c in df.columns if c.startswith("Stato di"))
    out = df.rename(columns={"Codice Istat": "territory", code: "code", name: "name", "Totale": "value"})
    out = out[["territory", "code", "name", "value"]]
    if out.duplicated(["territory", "code"]).any() or out.groupby("code")["name"].nunique().max() != 1:
        raise ValueError(f"{kind}: duplicated territory x country or a country code with two names")
    if (out["value"] < 0).any():
        raise ValueError(f"{kind}: negative counts")
    return out


def english_names(year: int) -> dict[int, str]:
    rs = json.loads((RAW / f"situas_paesi_esteri_{year}.json").read_text(encoding="utf-8"))["resultset"]
    return {int(r["CODICE_ISTAT"]): r["DENOMINAZIONE_EN"].strip() for r in rs}


def check_sums(kind: str, wide: pd.DataFrame) -> None:
    """Published provinces (3 digits), macro-areas (1) and Italy = sums of their municipalities (6 digits)."""
    t = wide.index.to_series()
    muni = wide[t.str.len() == 6]
    by_prov = muni.groupby(muni.index.str[:3]).sum()
    prov = wide[t.str.len() == 3]
    if set(by_prov.index) != set(prov.index) or not (by_prov.loc[prov.index] == prov).all().all():
        raise ValueError(f"{kind}: provinces are not the sums of their municipalities")
    if not (muni.sum() == wide.loc["IT"]).all():
        raise ValueError(f"{kind}: Italy is not the sum of its municipalities")
    regions = wide[t.str.len() == 2].drop(index="IT")
    macro = wide[t.str.len() == 1]
    if not (regions.sum() == wide.loc["IT"]).all() or not (macro.sum() == wide.loc["IT"]).all():
        raise ValueError(f"{kind}: regions or macro-areas do not add up to Italy")


def transform() -> tuple[pd.DataFrame, dict]:
    year = newest_year()
    en = english_names(year)
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("IT_")].copy()
    lau["muni"] = lau["lau_id"].str[3:]
    lau["prov"] = lau["muni"].str[:3]
    if lau.groupby("prov")["nuts3"].nunique().max() != 1 or lau.groupby("nuts3")["prov"].nunique().max() != 1:
        raise ValueError("ISTAT provinces are not one NUTS 3 unit each")
    prov_nuts3 = lau.drop_duplicates("prov").set_index("prov")["nuts3"]
    lau_ids = set(lau["muni"])
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])

    rows, labels = [], {}
    for kind, variable in KINDS.items():
        df = read_kind(kind, year)
        names = df.drop_duplicates("code").set_index("code")["name"]
        lab = {}
        for code, name in names.items():
            if code == STATELESS[0]:
                if name != STATELESS[1]:
                    raise ValueError(f"code 999 is {name!r}, expected {STATELESS[1]!r}")
                lab[name] = STATELESS[2]
            elif code in en:
                lab[name] = en[code]
            else:
                raise ValueError(f"{kind}: country code {code} ({name}) not in SITUAS")
        labels[variable] = lab
        wide = df.pivot(index="territory", columns="code", values="value").fillna(0)
        check_sums(kind, wide)
        wide.columns = [names[c] for c in wide.columns]
        t = wide.index.to_series()
        prov = wide[t.str.len() == 3]
        if set(prov.index) != set(prov_nuts3.index):
            raise ValueError(f"{kind}: provinces differ from LAU 2024: {set(prov.index) ^ set(prov_nuts3.index)}")
        n3 = prov.set_axis([prov_nuts3[p] for p in prov.index])
        n2 = n3.groupby(n3.index.str[:4]).sum()
        munis = [m for m in wide.index if len(m) == 6 and m in lau_ids]
        series = [("NUTS0", "NUTS2024", {"IT": wide.loc["IT"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
                  ("NUTS3", "NUTS2024", dict(n3.iterrows())),
                  ("LAU", "LAU2024", {f"IT_{m}": wide.loc[m] for m in munis})]
        for level, bv, data in series:
            for rid, s in data.items():
                s = s[s > 0]
                tot = s.sum()
                rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                              variable=variable, category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                         for c, v in s.items()]
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                          category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                     for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                     if rid not in data]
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
