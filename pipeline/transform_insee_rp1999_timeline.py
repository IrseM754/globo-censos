"""France, INSEE population census 1999 (download_insee_rp1999_timeline.py) -> common format, for the first step of
the timeline (QUESTIONS.md Q125: the last official figures up to 2000).

Reads   data/raw/france/insee_rp1999_timeline/rp99pipe_{l1,cd-l2,cd-l3}.xls
Writes  data/processed/france_insee_rp1999_timeline.csv and the .labels_en.json sidecar

"Population immigrée et population étrangère en 1999" (Recensement de la population 1999, exploitation
complémentaire; census day 8 March 1999), both sexes ("ENSEMBLE" block of each table):

  citizenship_country  "Français de naissance" and "Français par acquisition" (table L1) + the foreigners by
                       nationality (table CD-L3). Checked: the nationalities add up to the foreigners of CD-L3, which
                       equal the "Étrangers" of L1, and the three groups add up to the population of L1.
                       The column "Autres UE" of CD-L3 is wrong as published (see WRONG_COLUMN): it is taken as
                       "Total UE" minus the seven EU nationalities listed.
  country_of_birth     "Nés en France" and "Nés à l'étranger, Français de naissance" (table L1) + the immigrants by
                       country of birth (table CD-L2). INSEE definition, as in the later censuses of
                       france/insee_rp_timeline: an immigrant is a person born abroad as a foreigner; here INSEE
                       publishes the non-immigrants in their two parts, which are kept apart (nothing is summed).
                       Checked: the countries add up to the immigrants of CD-L2 = "Total immigrés" of L1, and the
                       parts add up to the population.

Categories: the column headings as published (footnote marks removed); the "Total ..." columns and the continent
headings are not categories. "Ex-URSS" / "Ex-Soviétiques" cover only the European republics and "Ex-Yougoslavie" /
"Ex-Yougoslaves" every successor state (footnotes of the tables).

Levels:
  NUTS0  France = the "ENSEMBLE" row, which is METROPOLITAN France (58 513 700 inhabitants): the publication has no
         figures for the overseas departments.
  NUTS2  the 22 regions of 1999 = the NUTS 2 units of metropolitan France in NUTS 2024 (same territories), matched
         by name ("Centre" = "Centre — Val de Loire", its name since 2015). The regions are checked to add up to
         metropolitan France.
The publication has no table by department or commune. Every other NUTS 0 / NUTS 2 region of the catalogue gets
'no data'.

English labels: country names, as the later INSEE sources of the project do for the same nationalities (EN below).
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "france/insee_rp1999_timeline"
RAW = schema.RAW_DIR / "france" / "insee_rp1999_timeline"
OUT = schema.PROCESSED_DIR / "france_insee_rp1999_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "france_insee_rp1999_timeline.labels_en.json"
YEAR = 1999
BOUNDARY = "NUTS2024"
LAYER = "culture"
FILES = ("rp99pipe_l1.xls", "rp99pipe_cd-l2.xls", "rp99pipe_cd-l3.xls")
METRO_POPULATION = 58513700
BORN_IN_FRANCE = "Nés en France"
BORN_ABROAD_FRENCH = "Nés à l'étranger, Français de naissance"
FRENCH_BY_BIRTH, FRENCH_BY_ACQUISITION = "Français de naissance", "Français par acquisition"
# L1: column -> (heading path that must be found in the header rows of that column or to its left, our name)
L1_COLUMNS = {1: "born_in_france", 6: "born_abroad_french", 9: "immigrants", 10: "population",
              11: "french_by_birth", 12: "french_by_acquisition", 13: "foreigners"}
REGION_ALIAS = {"centre": "centre val de loire"}        # renamed in 2015, same territory
# CD-L3 as published does not add up: its column "Autres UE" is too high in every row (France: 108 882, when
# "Total UE" minus the seven EU nationalities listed leaves 33 348; the national table CD-N3 of the same publication
# gives 33 361 for those other EU nationalities), while "Total UE", "Total Europe" and "Total" are consistent with
# each other and with table L1. The column is therefore taken as "Total UE" minus the seven listed EU nationalities
# (a difference of published figures); the result is checked to add up to the published total of every row.
WRONG_COLUMN = {"rp99pipe_cd-l3.xls": ("Autres UE", "Total UE", ["Allemands", "Belges", "Britanniques", "Espagnols",
                                                                  "Italiens", "Néerlandais", "Portugais"])}
EN = {
    FRENCH_BY_BIRTH: "French by birth", FRENCH_BY_ACQUISITION: "French by acquisition",
    BORN_IN_FRANCE: "Born in France", BORN_ABROAD_FRENCH: "Born abroad, French by birth",
    # CD-L3 (nationalities)
    "Allemands": "Germany", "Belges": "Belgium", "Britanniques": "United Kingdom", "Espagnols": "Spain",
    "Italiens": "Italy", "Néerlandais": "Netherlands", "Portugais": "Portugal",
    "Autres UE": "Other countries in European Union", "Polonais": "Poland", "Roumains": "Romania",
    "Suisses": "Switzerland", "Ex-Soviétiques": "Former USSR (European republics)",
    "Ex-Yougoslaves": "Former Yugoslavia", "Autres Européens": "Other countries in Europe",
    "Algériens": "Algeria", "Marocains": "Morocco", "Tunisiens": "Tunisia", "Camerounais": "Cameroon",
    "Congolais": "Congo", "Ivoiriens": "Côte d'Ivoire", "Malgaches": "Madagascar", "Maliens": "Mali",
    "Mauriciens": "Mauritius", "Sénégalais": "Senegal", "Zaïrois": "Democratic Republic of the Congo",
    "Autres Africains": "Other countries in Africa", "Cambodgiens": "Cambodia", "Chinois": "China",
    "Laotiens": "Laos", "Sri-Lankais": "Sri Lanka", "Turcs": "Türkiye", "Vietnamiens": "Viet Nam",
    "Autres Asiatiques": "Other countries in Asia", "Américains (E.U.)": "United States", "Brésiliens": "Brazil",
    "Canadiens": "Canada", "Haïtiens": "Haiti", "Autres Américains": "Other countries in America",
    "Nationalités d'Océanie": "Australia-Oceania",
    # CD-L2 (countries of birth)
    "Allemagne": "Germany", "Belgique": "Belgium", "Royaume-Uni": "United Kingdom", "Espagne": "Spain",
    "Italie": "Italy", "Pays-Bas": "Netherlands", "Portugal": "Portugal", "Pologne": "Poland",
    "Roumanie": "Romania", "Suisse": "Switzerland", "Ex-URSS": "Former USSR (European republics)",
    "Ex-Yougoslavie": "Former Yugoslavia", "Autres Europe": "Other countries in Europe", "Algérie": "Algeria",
    "Maroc": "Morocco", "Tunisie": "Tunisia", "Cameroun": "Cameroon", "Congo": "Congo",
    "Côte-d'Ivoire": "Côte d'Ivoire", "Madagascar": "Madagascar", "Mali": "Mali", "Maurice (île)": "Mauritius",
    "Sénégal": "Senegal", "Congo (Rép. Dém., ex-Zaïre)": "Democratic Republic of the Congo",
    "Autres Afrique": "Other countries in Africa", "Cambodge": "Cambodia", "Chine (Rép. Pop)": "China",
    "Laos": "Laos", "Sri-Lanka": "Sri Lanka", "Turquie": "Türkiye", "Viet Nam": "Viet Nam",
    "Autres Asie": "Other countries in Asia", "Amérique (E.U.)": "United States", "Brésil": "Brazil",
    "Canada": "Canada", "Haïti": "Haiti", "Autres Amérique": "Other countries in America",
    "Pays d'Océanie": "Australia-Oceania",
}


def have_raw() -> bool:
    return all((RAW / f).is_file() for f in FILES)


def clean(s) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\(\d\)", "", str(s))).strip()


def key(name: str) -> str:
    s = unicodedata.normalize("NFKD", name.replace("’", "'")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()


def sheet(name: str) -> list[list]:
    s = xlrd.open_workbook(RAW / name).sheet_by_index(0)
    return [s.row_values(i) for i in range(s.nrows)]


def block(rows: list[list]) -> tuple[int, list[list]]:
    """(index of the first data row, the 'ENSEMBLE' row and the region rows under it, up to the first empty row)."""
    start = next(i for i, r in enumerate(rows) if clean(r[0]) == "ENSEMBLE")
    out = []
    for r in rows[start:]:
        if not clean(r[0]):
            break
        out.append(r)
    if len(out) != 23:
        raise ValueError(f"{len(out) - 1} regions under ENSEMBLE, expected 22")
    return start, out


def detailed(name: str) -> pd.DataFrame:
    """CD-L2 / CD-L3: frame (index = 'ENSEMBLE' + regions, columns = the leaf headings), checked against 'Total'."""
    rows = sheet(name)
    start, data = block(rows)
    header = rows[2:start]
    leaves, totals = {}, {}
    for c in range(2, len(rows[2])):
        path = [clean(h[c]) for h in header if clean(h[c]) and clean(h[c]) != "dont :"]
        if path and path[-1].startswith("Total"):
            totals[path[-1]] = c
        elif path:
            if path[-1] in leaves.values():
                raise ValueError(f"{name}: heading {path[-1]} twice")
            leaves[c] = path[-1]
    if clean(header[0][1]) != "Total":
        raise ValueError(f"{name}: no total column")
    index = [clean(r[0]) for r in data]
    wide = pd.DataFrame({n: [float(r[c]) for r in data] for c, n in leaves.items()}, index=index)
    total = pd.Series([float(r[1]) for r in data], index=index)
    if name in WRONG_COLUMN:
        column, group_total, others = WRONG_COLUMN[name]
        if (wide.sum(axis=1) - total).abs().min() == 0:
            raise ValueError(f"{name}: the table adds up as published; remove it from WRONG_COLUMN")
        group = pd.Series([float(r[totals[group_total]]) for r in data], index=index)
        wide[column] = group - wide[others].sum(axis=1)
        if (wide[column] < 0).any():
            raise ValueError(f"{name}: negative {column}")
    if (wide.sum(axis=1) - total).abs().max() > 0:
        raise ValueError(f"{name}: the detailed columns do not add up to the total")
    return wide


def population() -> pd.DataFrame:
    rows = sheet("rp99pipe_l1.xls")
    start, data = block(rows)
    head = " | ".join(clean(x) for r in rows[2:start] for x in r if clean(x))
    for needed in ("Nés en France", "Nés à l'étranger", "Total immigrés", "Population totale", FRENCH_BY_BIRTH,
                   FRENCH_BY_ACQUISITION, "Étrangers"):
        if needed not in head:
            raise ValueError(f"L1: heading {needed} not found")
    df = pd.DataFrame({n: [float(r[c]) for r in data] for c, n in L1_COLUMNS.items()}, index=[clean(r[0]) for r in data])
    if (df[["french_by_birth", "french_by_acquisition", "foreigners"]].sum(axis=1) - df["population"]).abs().max() or \
            (df[["born_in_france", "born_abroad_french", "immigrants"]].sum(axis=1) - df["population"]).abs().max():
        raise ValueError("L1: the parts do not add up to the population")
    return df


def transform() -> tuple[pd.DataFrame, dict]:
    pop, immigrants, foreigners = population(), detailed("rp99pipe_cd-l2.xls"), detailed("rp99pipe_cd-l3.xls")
    if list(pop.index) != list(immigrants.index) or list(pop.index) != list(foreigners.index):
        raise ValueError("the tables list different regions")
    if (immigrants.sum(axis=1) - pop["immigrants"]).abs().max() or (foreigners.sum(axis=1) - pop["foreigners"]).abs().max():
        raise ValueError("CD-L2 / CD-L3 totals differ from L1")
    if pop.loc["ENSEMBLE", "population"] != METRO_POPULATION or \
            (pop.drop(index="ENSEMBLE").sum() - pop.loc["ENSEMBLE"]).abs().max():
        raise ValueError("the regions do not add up to metropolitan France")
    frames = {
        "citizenship_country": pd.concat([pop[["french_by_birth", "french_by_acquisition"]].rename(columns={
            "french_by_birth": FRENCH_BY_BIRTH, "french_by_acquisition": FRENCH_BY_ACQUISITION}), foreigners], axis=1),
        "country_of_birth": pd.concat([pop[["born_in_france", "born_abroad_french"]].rename(columns={
            "born_in_france": BORN_IN_FRANCE, "born_abroad_french": BORN_ABROAD_FRENCH}), immigrants], axis=1),
    }
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts[nuts["boundary_version"] == BOUNDARY]
    fr2 = nuts[(nuts["level"] == "NUTS2") & nuts["region_id"].str.startswith("FR")]
    by_name = {key(n): rid for n, rid in zip(fr2["name"], fr2["region_id"])}
    region_id = {"ENSEMBLE": "FR"}
    for name in pop.index[1:]:
        k = key(name)
        region_id[name] = by_name[REGION_ALIAS.get(k, k)]
    if len(set(region_id.values())) != 23:
        raise ValueError("two regions on one NUTS 2 unit")
    rows, labels = [], {}
    for variable, wide in frames.items():
        if (wide.sum(axis=1) - pop["population"]).abs().max():
            raise ValueError(f"{variable}: categories do not add up to the population")
        labels[variable] = {c: EN[c] for c in wide.columns}
        for name, s in wide.iterrows():
            s = s[s > 0]
            rows += [dict(region_id=region_id[name], level="NUTS0" if name == "ENSEMBLE" else "NUTS2",
                          boundary_version=BOUNDARY, year=YEAR, layer=LAYER, variable=variable, category=k,
                          value=float(v), share=v / s.sum(), source_id=SOURCE_ID) for k, v in s.items()]
        have = set(region_id.values())
        rows += [dict(region_id=rid, level=lv, boundary_version=BOUNDARY, year=YEAR, layer=LAYER, variable=variable,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for lv in ("NUTS0", "NUTS2") for rid in nuts.loc[nuts["level"] == lv, "region_id"] if rid not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by level", d.drop_duplicates(["level", "region_id"]).groupby("level").size()
          .to_dict(), "; categories", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
