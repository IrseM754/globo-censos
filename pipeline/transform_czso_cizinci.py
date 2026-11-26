"""Czechia, ČSÚ foreigners by citizenship (open dataset 290038) -> common format.

Reads   data/raw/cesko/czso_cizinci/290038-*data*.zip and cis3228_{cs,en}.csv   (download_czso_cizinci.py)
Writes  data/processed/cesko_czso_cizinci.csv and the .labels_en.json sidecar

Newest official citizenship figures for Czechia (QUESTIONS.md Q55 answered by Q58): foreigners registered by the
Ministry of the Interior at 31 December (temporary, long-term, permanent residence, long-term visas, temporary
protection; asylum holders excluded). FOREIGN RESIDENTS ONLY: variable `foreign_citizenship_country`, base = the
foreign residents, labelled as such in the web; Czech citizens are not in the dataset and are never derived from
another source (Q58.3).

Levels: Czechia (NUTS 0, the published total), the 14 kraje (NUTS 3 2024, joined by the kraj name published with
every okres, which is the NUTS 3 name) as exact sums of their okresy, and the 8 NUTS 2 units as exact sums of their
kraje. Foreigners whose okres is unknown ("nezjištěno") are only in the Czechia total. The okresy (LAU 1) themselves
are not drawn: the map has no okres geometry.

Categories: citizenship names as published (Czech, rule 3), including "bez státního občanství" (stateless) and
"Nezjištěno" (not stated). English names, so that the mode reads alike with Germany's register: the Eurostat CITIZEN
label (the list downloaded with the Destatis source) of the ISO alpha-2 code that the ČSÚ code list 3228 gives each
citizenship (`kod_sdmx`; Eurostat writes EL/UK for GR/GB); where the code list has no country code there (Kosovo,
the occupied Palestinian territory, not stated: `EUR_OTH`/`UNK`), the English edition of the ČSÚ code list itself.
(The ČSÚ English short names alone are partly outdated, e.g. "The Former Yugoslav Republic of Macedonia" for
"Severní Makedonie".) Totals, sex and age rows are not categories. Both identities (citizenships = total of each
okres; okresy + unknown = Czechia) are checked exactly.
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "cesko/czso_cizinci"
RAW = schema.RAW_DIR / "cesko" / "czso_cizinci"
OUT = schema.PROCESSED_DIR / "cesko_czso_cizinci.csv"
LABELS_OUT = schema.PROCESSED_DIR / "cesko_czso_cizinci.labels_en.json"
LAYER = "culture"
VARIABLE = "foreign_citizenship_country"
COUNTRY_CIS, OKRES_CIS = "97", "101"
UNKNOWN_KRAJ = "9999"
EUROSTAT_CITIZEN = schema.RAW_DIR / "deutschland" / "destatis_azr2025" / "eurostat_citizen_en.tsv"
EUROSTAT_CODE = {"GR": "EL", "GB": "UK"}


def data_file() -> Path:
    (path,) = sorted(RAW.glob("290038-*data*.zip"))
    return path


def load() -> pd.DataFrame:
    with zipfile.ZipFile(data_file()) as z:
        (name,) = z.namelist()
        with z.open(name) as f:
            d = pd.read_csv(f, dtype=str, encoding="utf-8")
    d = d[d["pohlavi_kod"].isna() & d["vek_kod"].isna()].copy()   # both sexes, all ages
    d["hodnota"] = pd.to_numeric(d["hodnota"], errors="raise")
    return d


def codelist(lang: str) -> dict[str, str]:
    c = pd.read_csv(RAW / f"cis3228_{lang}.csv", dtype=str, keep_default_na=False, encoding="utf-8")
    return dict(zip(c["chodnota"], c["zkrtext"]))


def english() -> dict[str, str]:
    """{ČSÚ citizenship code: English name}: Eurostat CITIZEN label of its ISO alpha-2 code, else ČSÚ English."""
    c = pd.read_csv(RAW / "cis3228_en.csv", dtype=str, keep_default_na=False, encoding="utf-8")
    eu = pd.read_csv(EUROSTAT_CITIZEN, sep="\t", header=None, dtype=str, keep_default_na=False,
                     names=["code", "label"])
    eu = dict(zip(eu["code"], eu["label"]))
    out = {}
    for code, iso, own in zip(c["chodnota"], c["kod_sdmx"], c["zkrtext"]):
        iso = EUROSTAT_CODE.get(iso, iso)
        out[code] = eu[iso] if len(iso) == 2 and iso in eu else own
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    d = load()
    years = d["rok"].unique()
    if len(years) != 1:
        raise ValueError(f"several years {years}")
    year = int(years[0])
    cs, en = codelist("cs"), english()
    cats = d[d["stobcan_kod"].notna()]
    names = cats.drop_duplicates("stobcan_kod").set_index("stobcan_kod")["stobcan_txt"].str.strip()
    if (names.index.map(cs) != names.values).any():
        raise ValueError("dataset names differ from the ČSÚ code list")
    if names.duplicated().any():
        raise ValueError("two codes share one name")
    labels = {names[k]: en[k] for k in names.index}
    if any(not v for v in labels.values()):
        raise ValueError("citizenship without English name")

    tot = d[d["stobcan_kod"].isna()].set_index("vuzemi_kod")["hodnota"]
    by_area = cats.pivot_table(index="vuzemi_kod", columns="stobcan_kod", values="hodnota", aggfunc="sum",
                               fill_value=0)
    if ((by_area.sum(axis=1) - tot.reindex(by_area.index)).abs() > 0).any():
        raise ValueError("citizenships do not add up to the published totals")
    country = cats["vuzemi_cis"] == COUNTRY_CIS
    (cz_code,) = cats.loc[country, "vuzemi_kod"].unique()
    okres = cats[cats["vuzemi_cis"] == OKRES_CIS]
    okres_sum = okres.groupby("stobcan_kod")["hodnota"].sum()
    if not okres_sum.reindex(by_area.columns, fill_value=0).equals(by_area.loc[cz_code].astype(okres_sum.dtype)):
        raise ValueError("okresy (incl. unknown) do not add up to Czechia")

    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    n3 = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("CZ")]
    kraj_nuts3 = dict(zip(n3["name"], n3["region_id"]))
    known = okres[okres["kraj_kod"] != UNKNOWN_KRAJ]
    missing = set(known["kraj_txt"]) - set(kraj_nuts3)
    if missing or len(set(known["kraj_txt"])) != len(kraj_nuts3):
        raise ValueError(f"kraje and NUTS 3 do not match: {missing}")
    known = known.assign(nuts3=known["kraj_txt"].map(kraj_nuts3))
    series = {
        "NUTS0": {"CZ": by_area.loc[cz_code]},
        "NUTS3": {r: g.groupby("stobcan_kod")["hodnota"].sum() for r, g in known.groupby("nuts3")},
        "NUTS2": {r: g.groupby("stobcan_kod")["hodnota"].sum() for r, g in known.groupby(known["nuts3"].str[:4])},
    }
    n2 = set(nuts.loc[(nuts["level"] == "NUTS2") & nuts["region_id"].str.startswith("CZ"), "region_id"])
    if set(series["NUTS2"]) != n2:
        raise ValueError(f"NUTS 2 units differ: {sorted(series['NUTS2'])} / {sorted(n2)}")

    rows = []
    for level, regions in series.items():
        for rid, s in regions.items():
            s = s[s > 0]
            total = s.sum()
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=LAYER,
                          variable=VARIABLE, category=names[code], value=float(v), share=v / total,
                          source_id=SOURCE_ID) for code, v in s.items()]
        ids = nuts.loc[nuts["level"] == level, "region_id"]   # every other region of the catalogue: explicit no data
        rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=LAYER,
                      variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for rid in ids if rid not in regions]
    used = {r["category"] for r in rows} - {schema.NO_DATA_CATEGORY}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: {c: labels[c] for c in used}}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False, encoding="utf-8")
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
          "; categories", d["category"].nunique())
    cz = d[d["region_id"] == "CZ"].nlargest(5, "value")
    print(cz[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
