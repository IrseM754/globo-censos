"""France, INSEE population censuses RP 2008, 2013 and 2018 (download_insee_rp_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/france/insee_rp_timeline/<year>/*.zip (+ page_*.html for the code lists of the commune files)
        data/raw/france/insee_populations_legales/v_mvt_commune_2025.csv (COG commune movements, download_insee_population.py)
Writes  data/processed/france_insee_rp_timeline.parquet (parquet: the LAU 'no data' rows of all Europe make a CSV of
        tens of MB) and the .labels_en.json sidecar

Same variables, levels and rules as transform_insee_rp2023.py (the newest year, source france/insee_rp2023), one block
per census year. INSEE tables (same code lists every year; values are weighted estimates, shares are of their sum):

  citizenship_country           TD_NAT1_V2 (NAT13): current nationality in 13 groups, "Français de naissance" and
                                "Français par acquisition" kept apart; France + the 96 metropolitan departments
  citizenship_country_detailed  TD_NAT1_V3 (NATE49_B): 48 groups, France + departments of 500 000 inhabitants or more
  country_of_birth              "Non immigrés" (BTT_TD_IMG1A, IMMI = 2, communes summed to their department / to France)
                                + the immigrants by country of birth in 11 groups (TD_IMG1B_V1, PNAI12_A). INSEE
                                definition: an immigrant is a person born abroad as a foreigner; the non-immigrants
                                include the French born abroad
  country_of_birth_detailed     same with the immigrants in 47 groups (TD_IMG1B_V2, PNAI48_A), France + departments of
                                500 000 inhabitants or more
  citizenship                   BTT_TD_NAT1 (INATC): "Français" / "Étrangers" in every commune (LAU)

Checks: the groups of every territory add up to its published total ("ENS"); the communes of BTT_TD_IMG1A add up to the
departments' immigrants of TD_IMG1B and to the population of TD_NAT1 (relative gap < CROSS_TOL) before their non-immigrants
are used; non-immigrants + immigrants = population.

Categories: French labels as published in each table's code list (meta_*.csv inside the zip; for the commune files the
variable list of the page, first letter capitalised). They differ in form from the RP 2023 Melodi labels (e.g.
"Algériens" for the nationality, "Autres nationalités" for "Reste du monde"); the English sidecar gives each code the
English name used for the same code of france/insee_rp2023 (EN below), so both editions share legend and colours.

Levels:
  NUTS0  France ("FE" row: metropolitan France + the overseas departments; Mayotte is not in these censuses).
  NUTS3  departments, through the same department -> NUTS 3 2024 correspondence as transform_insee_rp2023. The tables
         give no overseas department on its own: FRY10-FRY40 and Mayotte (FRY50) get 'no data'.
  NUTS2  exact sums of their departments, only when every department of the NUTS 2 region has data.
  LAU    communes in each census's own geography (2008: 1 January 2010, 2013: 1 January 2015, 2018: 1 January 2021;
         INSEE publishes no edition of these tables in today's geography). A commune keeps its figure only if no COG
         movement other than a renaming touched its code after that date and up to 1 January 2024 (LAU 2024): merged,
         split or recoded communes get 'no data', a figure is never split or summed onto another polygon. Uninhabited
         communes (no breakdown) get 'no data'.
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row in every year.
"""
from __future__ import annotations

import html
import json
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "france/insee_rp_timeline"
RAW = schema.RAW_DIR / "france" / "insee_rp_timeline"
MVT = schema.RAW_DIR / "france" / "insee_populations_legales" / "v_mvt_commune_2025.csv"
OUT = schema.PROCESSED_DIR / "france_insee_rp_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "france_insee_rp_timeline.labels_en.json"
LAYER = "culture"
YEARS = (2008, 2013, 2018)
# Geography of each release (stated on its summary page) and pages holding the code lists of the commune files.
GEOGRAPHY = {2008: "2010-01-01", 2013: "2015-01-01", 2018: "2021-01-01"}
PAGES = {2008: ("2119925", "2119920"), 2013: ("2044953", "2044951"), 2018: ("5395867", "5395871")}
LAU_DATE = "2024-01-01"
RENAME = "10"
TOTAL = "ENS"
# Tables of the same census agree up to the weighting of each table: the 48-group tables of 2008 differ from the
# 13-group table and the commune bases by up to ~2e-4 of a department's population.
CROSS_TOL = 1e-3

# English name of each code: the one france/insee_rp2023 uses for the same group (labels_en of its code lists).
_EU, _EUR, _AFR, _ASIA, _AM = ("Other countries in European Union", "Other countries in Europe",
                               "Other countries in Africa", "Other countries in Asia", "Other countries in America")
EN = {
    "NAT13": {"00": "French by birth", "01": "French by acquisition", "02": "Portugal", "03": "Italy", "04": "Spain",
              "05": _EU, "06": _EUR, "07": "Algeria", "08": "Morocco", "09": "Tunisia", "10": _AFR, "11": "Türkiye",
              "12": "Rest of the world"},
    "NATE49_B": {"1": "French by birth", "2": "French by acquisition", "3": "Portugal", "4": "Italy", "5": "Spain",
                 "6": "United Kingdom", "7": "Germany", "8": "Belgium", "9": "Poland", "10": "Romania",
                 "11": "Netherlands", "12": _EU, "13": "Serbia", "14": "Switzerland", "15": "Russia", "16": _EUR,
                 "17": "Algeria", "18": "Morocco", "19": "Tunisia", "20": "Senegal", "21": "Côte d'Ivoire",
                 "22": "Cameroon", "23": "Mali", "24": "Congo", "25": "Madagascar", "26": "Mauritius",
                 "27": "Comoros", "28": "Guinea", "29": "Angola", "30": "Mauritania", "31": _AFR, "32": "Türkiye",
                 "33": "China", "34": "Viet Nam", "35": "Cambodia", "36": "Lebanon", "37": "Sri Lanka", "38": "India",
                 "39": "Pakistan", "40": "Japan", "41": _ASIA, "42": "Haiti", "43": "Brazil", "44": "United States",
                 "45": "Colombia", "46": "Canada", "47": _AM, "48": "Australia-Oceania"},
    "PNAI12_A": {"02": "Portugal", "03": "Italy", "04": "Spain", "05": _EU, "06": _EUR, "07": "Algeria",
                 "08": "Morocco", "09": "Tunisia", "10": _AFR, "11": "Türkiye", "12": "Rest of the world"},
    "PNAI48_A": {"01": "Portugal", "02": "Italy", "03": "Spain", "04": "United Kingdom", "05": "Germany",
                 "06": "Belgium", "07": "Poland", "08": "Romania", "09": "Netherlands", "10": _EU, "11": "Serbia",
                 "12": "Switzerland", "13": "Russia", "14": _EUR, "15": "Algeria", "16": "Morocco", "17": "Tunisia",
                 "18": "Senegal", "19": "Côte d'Ivoire", "20": "Cameroon", "21": "Mali", "22": "Congo",
                 "23": "Democratic Republic of the Congo", "24": "Madagascar", "25": "Mauritius", "26": "Comoros",
                 "27": "Guinea", "28": "Angola", "29": "Mauritania", "30": _AFR, "31": "Türkiye", "32": "China",
                 "33": "Viet Nam", "34": "Cambodia", "35": "Lebanon", "36": "Sri Lanka", "37": "India",
                 "38": "Pakistan", "39": "Japan", "40": _ASIA, "41": "Haiti", "42": "Brazil", "43": "United States",
                 "44": "Colombia", "45": "Canada", "46": _AM, "47": "Australia-Oceania"},
    "INATC": {"1": "French", "2": "Foreigner"},
    "IMMI": {"2": "Non-immigrant"},
}
# (variable, nationality/birth table, code concept)
TD_TABLES = [("citizenship_country", "TD_NAT1_V2", "NAT13"), ("citizenship_country_detailed", "TD_NAT1_V3", "NATE49_B"),
             ("country_of_birth", "TD_IMG1B_V1", "PNAI12_A"), ("country_of_birth_detailed", "TD_IMG1B_V2", "PNAI48_A")]
BTT_TABLES = ("BTT_TD_NAT1", "BTT_TD_IMG1A")


def have_raw() -> bool:
    return MVT.is_file() and all((RAW / str(y) / f"{t}_{y}.zip").is_file()
                                 for y in YEARS for t in [*(t for _, t, _ in TD_TABLES), *BTT_TABLES])


def _member(z: zipfile.ZipFile, prefix: str) -> str:
    (name,) = [n for n in z.namelist() if n.lower().startswith(prefix.lower())]
    return name


def td(year: int, table: str, concept: str) -> tuple[pd.DataFrame, dict[str, str]]:
    """Rows of all ages and both sexes of a detailed table (NIVGEO, CODGEO, code, NB) and code -> French label."""
    with zipfile.ZipFile(RAW / str(year) / f"{table}_{year}.zip") as z:
        meta = pd.read_csv(z.open(_member(z, f"meta_{table}")), sep=";", dtype=str, encoding="utf-8-sig")
        df = pd.read_csv(z.open(_member(z, f"{table}_{year}.csv")), sep=";", dtype=str, encoding="utf-8-sig")
    meta = meta[meta["variable"] == concept]
    labels = dict(zip(meta["modalite"], meta["lib_modalite"].str.strip()))
    if set(labels) - {TOTAL} != set(EN[concept]):
        raise ValueError(f"{table} {year}: codes {sorted(set(labels) - {TOTAL})} differ from the expected list")
    if set(df["ANNEE"]) != {str(year)}:
        raise ValueError(f"{table} {year}: unexpected years {set(df['ANNEE'])}")
    df = df[(df["SEXE"] == TOTAL) & (df["AGE4"] == TOTAL) & df["NIVGEO"].isin(["FE", "DEP"])]
    df = df.assign(NB=df["NB"].astype(float))[["NIVGEO", "CODGEO", concept, "NB"]]
    return df, labels


def wide(df: pd.DataFrame, concept: str) -> pd.DataFrame:
    """CODGEO x code without the total, after checking the codes add up to it (FE row keyed "FR")."""
    w = df.assign(CODGEO=df["CODGEO"].where(df["NIVGEO"] != "FE", "FR")).pivot_table(
        index="CODGEO", columns=concept, values="NB", aggfunc="sum")
    total = w.pop(TOTAL)
    if ((w.sum(axis=1) - total).abs() / total).max() > 1e-6:
        raise ValueError(f"{concept}: codes do not add up to the total")
    return w.fillna(0.0)


def page_labels(year: int, page: str, variable: str) -> dict[str, str]:
    """code -> label of a variable in the "Liste des variables" of a page (first letter capitalised)."""
    t = (RAW / str(year) / f"page_{page}.html").read_text(encoding="utf-8")
    t = html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<script.*?</script>", "", t, flags=re.S)))
    lines = [ln.strip() for ln in t.split("\n") if ln.strip()]
    start = next(i for i, ln in enumerate(lines) if re.match(rf"{variable} : ", ln))
    out = {}
    for ln in lines[start + 1:]:
        m = re.match(r"^(\d+) : (.+)$", ln)
        if not m:
            break
        out[m.group(1)] = m.group(2)[:1].upper() + m.group(2)[1:]
    if not out:
        raise ValueError(f"page {page}: no code list for {variable}")
    return out


def btt(year: int, table: str, variable: str) -> pd.DataFrame:
    """Commune rows (NIVGEO COM) of a commune base: CODGEO x code of `variable`, all ages and sexes summed."""
    with zipfile.ZipFile(RAW / str(year) / f"{table}_{year}.zip") as z:
        raw = z.read(_member(z, f"{table}_{year}"))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    from io import StringIO
    df = pd.read_csv(StringIO(text), sep=";", dtype=str)
    df = df.rename(columns=lambda c: re.sub(r"^C_", "", c)).rename(columns={"NIVEAU": "NIVGEO"})
    df = df[df["NIVGEO"] == "COM"]
    df = df.assign(NB=df["NB"].str.replace(",", ".", regex=False).astype(float))
    return df.pivot_table(index="CODGEO", columns=variable, values="NB", aggfunc="sum").fillna(0.0)


def department(codes: pd.Index) -> pd.Index:
    return pd.Index([c[:3] if c.startswith("97") else c[:2] for c in codes])


def changed_communes(mvt: pd.DataFrame, since: str) -> set[str]:
    """Commune codes touched by any COG movement other than a renaming after `since` and up to LAU 2024."""
    m = mvt[mvt["MOD"] != RENAME]
    date = pd.to_datetime(m["DATE_EFF"])
    m = m[(date > pd.Timestamp(since)) & (date <= pd.Timestamp(LAU_DATE))]
    return set(m["COM_AV"]) | set(m["COM_AP"])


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
    lau_fr = {rid[3:] for rid in corr["lau_id"]}
    mvt = pd.read_csv(MVT, dtype=str, keep_default_na=False)

    rows, labels_en = [], {}

    def emit(year, variable, level, bv, series):
        # Territories without any breakdown (uninhabited communes) get 'no data'.
        series = {rid: s for rid, s in series.items() if s.sum() > 0}
        for rid, s in series.items():
            tot = s.sum()
            rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                             category=c, value=v, share=v / tot, source_id=SOURCE_ID) for c, v in s.items() if v > 0)
        rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                         category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                    for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                    if rid not in series)

    for year in YEARS:
        nat_page, immi_page = PAGES[year]
        # Commune bases: non-immigrants (IMMI = 2) and French / foreign (INATC).
        imm_lab = page_labels(year, immi_page, "IMMI")
        nat_lab = page_labels(year, nat_page, "INATC")
        img = btt(year, "BTT_TD_IMG1A", "IMMI")
        nat1 = btt(year, "BTT_TD_NAT1", "INATC")
        if set(img.columns) != {"1", "2"} or set(nat1.columns) != {"1", "2"}:
            raise ValueError(f"{year}: unexpected codes in the commune bases")
        img_dep = img.groupby(department(img.index)).sum()
        non_imm = pd.concat([img_dep["2"], pd.Series({"FR": img["2"].sum()})])
        pop = pd.concat([img_dep.sum(axis=1), pd.Series({"FR": img.to_numpy().sum()})])
        non_imm_label = imm_lab["2"]

        for variable, table, concept in TD_TABLES:
            df, lab = td(year, table, concept)
            w = wide(df, concept)
            if concept.startswith("PNAI"):
                imm_tot = w.sum(axis=1)
                gap = ((img_dep.reindex(w.index)["1"].fillna(img["1"].sum()) - imm_tot).abs() / imm_tot).max()
                if gap > CROSS_TOL:
                    raise ValueError(f"{table} {year}: communes' immigrants differ from the table by {gap:.2e}")
                w.insert(0, "IMMI_2", non_imm.loc[w.index])
                lab = {**lab, "IMMI_2": non_imm_label}
                en = {**EN[concept], "IMMI_2": EN["IMMI"]["2"]}
            else:
                en = EN[concept]
                gap = ((pop.loc[w.index] - w.sum(axis=1)).abs() / pop.loc[w.index]).max()
                if gap > CROSS_TOL:
                    raise ValueError(f"{table} {year}: population differs from the communes' by {gap:.2e}")
            if "IMMI_2" in w and ((w.sum(axis=1) - pop.loc[w.index]).abs() / pop.loc[w.index]).max() > CROSS_TOL:
                raise ValueError(f"{table} {year}: non-immigrants + immigrants differ from the population")
            labels_en.setdefault(variable, {}).update({lab[c]: en[c] for c in w.columns})
            w = w.rename(columns=lab)
            dep = w.drop(index="FR")
            if not set(dep.index) <= set(dep_nuts3.index):
                raise ValueError(f"{variable} {year}: departments without NUTS 3: {set(dep.index) - set(dep_nuts3.index)}")
            n3 = dep.set_axis(dep_nuts3.loc[dep.index].values)
            n2 = n3.groupby(n3.index.str[:4]).sum()
            n2 = n2[[n3_of_n2[r] <= set(n3.index) for r in n2.index]]
            emit(year, variable, "NUTS0", "NUTS2024", {"FR": w.loc["FR"]})
            emit(year, variable, "NUTS2", "NUTS2024", dict(n2.iterrows()))
            emit(year, variable, "NUTS3", "NUTS2024", dict(n3.iterrows()))

        # Communes in the census's own geography -> LAU 2024 where nothing changed.
        changed = changed_communes(mvt, GEOGRAPHY[year])
        # Same geography check: every unchanged commune of the base is in LAU 2024 and vice versa, except Mayotte and
        # Saint-Martin (not in these censuses) and a few uninhabited communes left out of the 2008 base.
        extra = set(nat1.index) - lau_fr - changed
        absent = {c for c in lau_fr - set(nat1.index) - changed if not c.startswith(("976", "978"))}
        if extra or len(absent) > 10:
            raise ValueError(f"{year}: unchanged communes differ between the commune base and LAU 2024: "
                             f"{sorted(extra)[:5]} / {sorted(absent)[:5]}")
        keep = nat1[nat1.index.isin(lau_fr) & ~nat1.index.isin(changed)].rename(columns=nat_lab)
        labels_en.setdefault("citizenship", {}).update({nat_lab[c]: EN["INATC"][c] for c in ("1", "2")})
        emit(year, "citizenship", "LAU", "LAU2024", {f"FR_{c}": s for c, s in keep.iterrows()})
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels_en


def main() -> int:
    df, labels_en = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels_en, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by variable, level and year",
          d.drop_duplicates(["variable", "level", "year", "region_id"]).groupby(["variable", "level", "year"]).size().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
