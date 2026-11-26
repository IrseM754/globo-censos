"""France, INSEE population census RP 2023 (1 January 2023): nationality and country of birth -> common format.

Reads   data/raw/france/insee_rp2023/*.parquet and their *.range.json code lists   (download_insee_rp2023.py)
Writes  data/processed/france_insee_rp2023.parquet and the .labels_en.json sidecar

Newest official figures for France (QUESTIONS.md Q58, Q61). Categories are the French labels of the INSEE code
lists (rule 3); the English labels come from the same code lists. Values are weighted census estimates (not
integers), shares are of their sum. Variables (never merged with the Eurostat 2021 census hub, which keeps its own
"culture__citizenship_country" / "culture__country_of_birth" keys):

  citizenship_country           NAT_AGESEX_NATIONALITY_R: current nationality in 13 groups, "Français de naissance"
                                and "Français par acquisition" kept apart (Q61), France + all 100 departments
  citizenship_country_detailed  NAT_AGESEX_NATIONALITY_D: same in 48 groups, only for France and the 52 departments
                                of 500 000 inhabitants or more (variant, Q61)
  country_of_birth              "Non immigré" (IMMI_AGESEXEMPSTA, IMMI = 0) + the immigrants by country of birth in
                                12 groups (IMMI_AGESEX_PAYSNAISS_R). INSEE definition: an immigrant is a person born
                                abroad as a foreigner; "Non immigré" includes the French born abroad (Q61)
  country_of_birth_detailed     same with the immigrants in 47 groups (IMMI_AGESEX_PAYSNAISS_D), France and the 52
                                departments of 500 000 inhabitants or more (variant)
  citizenship                   NAT_AGESEX_PRINC: "Français" / "Etranger" in every commune (variant at municipal level, Q61)

Levels:
  NUTS0  France ("F": metropolitan France and the overseas departments; Mayotte is not in the RP datasets).
  NUTS3  departments (department code -> NUTS 3 2024 through the Eurostat LAU 2024 - NUTS 2024 correspondence; one
         NUTS 3 per department, checked). Mayotte (FRY50) gets 'no data'.
  NUTS2  exact sums of their departments, only when every department of the NUTS 2 region has data (INSEE regions
         are NUTS 1 since 2016, so the published regional rows are not used).
  LAU    communes (geography of 1 January 2025) whose code still exists in LAU 2024 (communes merged in 2025 get
         'no data'; the 2025 new communes are not drawn: a 2024 commune is never filled from part of another).
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "france/insee_rp2023"
RAW = schema.RAW_DIR / "france" / "insee_rp2023"
OUT = schema.PROCESSED_DIR / "france_insee_rp2023.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "france_insee_rp2023.labels_en.json"
YEAR = 2023
LAYER = "culture"
STEM = "DS_RP_TD_{}_PRINC_2023"
# Shorter English names than the code list's for display (design decision, same countries).
EN_SHORT = {"United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
            "United States of America": "United States", "Russian Federation": "Russia", "Turkey": "Türkiye",
            "French citizen": "French", "Not migrant": "Non-immigrant"}


def labels(dataset: str, concept: str) -> dict[str, tuple[str, str]]:
    """code -> (French label, English label) of a dataset's code list."""
    j = json.loads((RAW / f"{STEM.format(dataset)}.range.json").read_text(encoding="utf-8"))
    (r,) = [r for r in j["range"] if r["concept"]["code"] == concept]
    return {v["code"]: (v["label"]["fr"], EN_SHORT.get(v["label"]["en"], v["label"]["en"])) for v in r["values"]}


def read(dataset: str, cols: list[str], **filters) -> pd.DataFrame:
    df = pd.read_parquet(RAW / f"{STEM.format(dataset)}.parquet",
                         columns=["GEO", "GEO_OBJECT", "AGE", "SEX", "OBS_VALUE", *cols])
    df = df[(df["AGE"] == "_T") & (df["SEX"] == "_T") & df["GEO_OBJECT"].isin(["FRANCE", "DEP", "COM"])]
    for c, v in filters.items():
        df = df[df[c] == v]
    df = df[(df["GEO_OBJECT"] != "FRANCE") | (df["GEO"] == "F")]
    for c in ("GEO", "GEO_OBJECT", *cols):
        df[c] = df[c].astype(str)
    return df


def wide(df: pd.DataFrame, obj: str, code_col: str) -> pd.DataFrame:
    """GEO x code values of one geography object, without the total, after checking the codes add up to it."""
    w = df[df["GEO_OBJECT"] == obj].pivot_table(index="GEO", columns=code_col, values="OBS_VALUE", aggfunc="sum")
    total = w.pop("_T")
    if ((w.sum(axis=1) - total).abs() / total).max() > 1e-6:
        raise ValueError(f"{code_col}: codes do not add up to the total")
    return w


def nationality(dataset: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """(France, departments) by nationality category (French label), French by birth / by acquisition apart."""
    df = read(f"NAT_AGESEX_NATIONALITY_{dataset}", ["NATIONALITY_TYPE", "NATIONALITY"])
    nat, typ = labels(f"NAT_AGESEX_NATIONALITY_{dataset}", "NATIONALITY"), \
        labels(f"NAT_AGESEX_NATIONALITY_{dataset}", "NATIONALITY_TYPE")
    out, en = [], {}
    for obj in ("FRANCE", "DEP"):
        d = df[df["GEO_OBJECT"] == obj]
        total = d[(d["NATIONALITY_TYPE"] == "_T") & (d["NATIONALITY"] == "_T")].set_index("GEO")["OBS_VALUE"]
        french = d[d["NATIONALITY_TYPE"].isin(["250_B", "250_N"]) & (d["NATIONALITY"] == "250")]
        french = french.pivot_table(index="GEO", columns="NATIONALITY_TYPE", values="OBS_VALUE", aggfunc="sum")
        foreign = wide(d[d["NATIONALITY_TYPE"] == "100"], obj, "NATIONALITY")
        w = pd.concat([french.rename(columns=lambda c: typ[c][0]), foreign.rename(columns=lambda c: nat[c][0])], axis=1)
        if ((w.sum(axis=1) - total.loc[w.index]).abs() / total.loc[w.index]).max() > 1e-6:
            raise ValueError(f"{dataset}: nationality groups do not add up to the population")
        out.append(w)
    en = {fr: e for fr, e in [*typ.values(), *nat.values()]}
    return out[0], out[1], en


def birth(dataset: str, non_immigrants: pd.Series, population: pd.Series, obj_frames: tuple[str, ...] = ("FRANCE", "DEP")):
    df = read(f"IMMI_AGESEX_PAYSNAISS_{dataset}", ["AREA_COUNTRY", "IMMI"], IMMI="1")
    area = labels(f"IMMI_AGESEX_PAYSNAISS_{dataset}", "AREA_COUNTRY")
    immi_label = labels("IMMI_AGESEXEMPSTA", "IMMI")["0"]
    out = []
    for obj in obj_frames:
        w = wide(df, obj, "AREA_COUNTRY").rename(columns=lambda c: area[c][0])
        w.insert(0, immi_label[0], non_immigrants.loc[w.index])
        if ((w.sum(axis=1) - population.loc[w.index]).abs() / population.loc[w.index]).max() > 1e-4:
            raise ValueError(f"{dataset}: non-immigrants + immigrants do not add up to the population")
        out.append(w)
    en = {fr: e for fr, e in area.values()} | {immi_label[0]: immi_label[1]}
    return out[0], out[1], en


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    corr = corr[corr["lau_id"].str.startswith("FR_")]
    code = corr["lau_id"].str[3:]
    corr = corr.assign(dep=code.where(code.str.startswith("97")).str[:3].fillna(code.str[:2]))
    dep_nuts3 = corr.drop_duplicates(["dep", "nuts3"]).set_index("dep")["nuts3"]
    if not dep_nuts3.index.is_unique:
        raise ValueError("a department maps to several NUTS 3 regions")
    n3_of_n2 = cat[(cat["boundary_version"] == "NUTS2024") & (cat["level"] == "NUTS3") & cat["region_id"].str.startswith("FR")]
    n3_of_n2 = n3_of_n2.groupby(n3_of_n2["region_id"].str[:4])["region_id"].apply(set)

    # Non-immigrants (whole population by immigrant status, every territory).
    st = read("IMMI_AGESEXEMPSTA", ["IMMI", "EMPSTA_ENQ"], EMPSTA_ENQ="_T")
    st = st[st["GEO_OBJECT"].isin(["FRANCE", "DEP"])]
    non_imm = st[st["IMMI"] == "0"].set_index("GEO")["OBS_VALUE"]
    pop = st[st["IMMI"] == "_T"].set_index("GEO")["OBS_VALUE"]

    pieces, en_all = [], {}
    for variable, (nat0, dep, en) in [
            ("citizenship_country", nationality("R")), ("citizenship_country_detailed", nationality("D")),
            ("country_of_birth", birth("R", non_imm, pop)), ("country_of_birth_detailed", birth("D", non_imm, pop))]:
        if len(dep) == 100 and ((dep.sum() - nat0.loc["F"]).abs() / nat0.loc["F"].sum()).max() > 1e-4:
            raise ValueError(f"{variable}: departments do not add up to France")
        if not set(dep.index) <= set(dep_nuts3.index):
            raise ValueError(f"{variable}: departments without NUTS 3: {set(dep.index) - set(dep_nuts3.index)}")
        n3 = dep.set_axis(dep_nuts3.loc[dep.index].values)
        n2 = n3.groupby(n3.index.str[:4]).sum()
        n2 = n2[[n3_of_n2[r] <= set(n3.index) for r in n2.index]]
        pieces.append((variable, [("NUTS0", "NUTS2024", {"FR": nat0.loc["F"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
                                  ("NUTS3", "NUTS2024", dict(n3.iterrows()))]))
        en_all[variable] = en

    com = read("NAT_AGESEX", ["NATIONALITY_TYPE"])
    typ = labels("NAT_AGESEX", "NATIONALITY_TYPE")
    cw = wide(com, "COM", "NATIONALITY_TYPE").rename(columns=lambda c: typ[c][0])
    cw = cw.set_axis("FR_" + cw.index)
    cw = cw[cw.index.isin(set(corr["lau_id"]))]
    pieces.append(("citizenship", [("LAU", "LAU2024", dict(cw.iterrows()))]))
    en_all["citizenship"] = {fr: e for fr, e in typ.values() if fr != "Total"}

    rows = []
    for variable, levels in pieces:
        for level, bv, series in levels:
            # Uninhabited communes (the Meuse villages "mortes pour la France") have no breakdown: 'no data'.
            series = {rid: s.astype(float).fillna(0.0) for rid, s in series.items() if s.fillna(0.0).sum() > 0}
            for rid, s in series.items():
                tot = s.sum()
                rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=variable,
                              category=c, value=v, share=v / tot, source_id=SOURCE_ID) for c, v in s.items() if v > 0]
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=variable,
                          category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                     for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                     if rid not in series]
    for v, en in en_all.items():
        en_all[v] = {k: e for k, e in en.items() if k != "Total"}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), en_all


def main() -> int:
    df, labels_en = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels_en, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by level",
          d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict())
    for v in d["variable"].unique():
        print(" ", v, d[(d["region_id"] == "FR") & (d["variable"] == v)][["category", "share"]].round(3).values.tolist()[:14])
    return 0


if __name__ == "__main__":
    sys.exit(main())
