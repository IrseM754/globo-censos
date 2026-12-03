"""Spain, INE 2001 census (download_ine_spain_censo2001_timeline.py) -> common format, for the timeline (QUESTIONS.md
Q84).

Reads   data/raw/espana/ine_censo2001_timeline/<ROWS>_<COLS>[_en].px
Writes  data/processed/espana_ine_censo2001_timeline.csv and the .labels_en.json sidecar

Censos de Población y Viviendas 2001 (reference date 1 November 2001), all residents ("Todas las personas"):
  citizenship_country  country of nationality (PAIS)
  country_of_birth     country of birth (PAIS_LN)
the same two variables as the register series (espana/ine_ecp_timeline, 2006-2021), which has no 2001 figures (the
ECP series start on 1 January 2002), so nothing is duplicated. Unlike the register, the census publishes the full
country list at every level. Categories = INE's countries as published (plus "Apátrida(s)"); the only aggregate is
the "TOTAL ..." row, checked to equal the sum of the countries in every region.

Levels: NUTS 0 (Spain = the TOTAL row), NUTS 2 (autonomous communities and cities, table CCAA) and NUTS 3
(provinces, table PROVINCIA). Geography as transform_ine_spain_ecp.py: province code -> NUTS 3 from the Eurostat
LAU 2024 - NUTS 2024 correspondence (provinces split into several NUTS 3 units: Illes Balears 07, Las Palmas 35 and
Santa Cruz de Tenerife 38 get no NUTS 3 rows); each community is matched to the NUTS 2 region whose provinces add up
exactly to its published population. Provinces are checked to add up to their communities and to Spain.
Municipalities: INE's system refuses country detail by municipality (statistical confidentiality), so there is no
LAU level. Every other region of the levels used gets 'no data'.

English labels: the English name already used for the same Spanish category by the other INE Spain sources in
config/categories.yaml, else INE's English edition of the same table (same order of categories, checked), with
the fixes of EN_FIXES where that edition leaves a name in Spanish or misspells it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_ine_spain_ecp as ecp  # noqa: E402

SOURCE_ID = "espana/ine_censo2001_timeline"
RAW = schema.RAW_DIR / "espana" / "ine_censo2001_timeline"
OUT = schema.PROCESSED_DIR / "espana_ine_censo2001_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "espana_ine_censo2001_timeline.labels_en.json"
YEAR = 2001
BOUNDARY = "NUTS2024"
LAYER = "culture"
VARIABLES = {"citizenship_country": "PAIS", "country_of_birth": "PAIS_LN"}
CATEGORIES_FILE = schema.ROOT / "config" / "categories.yaml"
# INE's 2001 English edition leaves some names in Spanish or misspells them; the usual English short name instead.
# Historical names as published are kept (Yugoslavia, Zaire, Macedonia, Swaziland).
EN_FIXES = {
    "Antigua y Barbuda": "Antigua and Barbuda", "Bielorrusia": "Belarus", "Birmania": "Myanmar/Burma",
    "Burkina Fasso": "Burkina Faso", "Cabo Verde": "Cape Verde", "Comores": "Comoros", "Granada": "Grenada",
    "Guinea Bissau": "Guinea-Bissau", "Irak": "Iraq", "Kazajstán": "Kazakhstan", "Kirgyistán": "Kyrgyzstan",
    "Nueva Zelanda": "New Zealand", "Níger": "Niger", "San Cristóbal y Nieves": "Saint Kitts and Nevis",
    "San Marino": "San Marino", "San Vicente y las Granadinas": "Saint Vincent and the Grenadines",
    "Santa Lucía": "Saint Lucia", "Santa Sede": "Holy See", "Santo Tomé y Príncipe": "São Tomé and Príncipe",
    "Sierra Leona": "Sierra Leone", "Surinam": "Suriname", "Tadyikistán": "Tajikistan",
}


def have_raw() -> bool:
    return all((RAW / f"{r}_{c}{s}.px").is_file() for r in ("PROVINCIA", "CCAA")
               for c in VARIABLES.values() for s in ("", "_en"))


def read_px(path: Path) -> tuple[dict[str, list[str]], dict[str, list[str]], list[str], list[str], list[float]]:
    """(VALUES per variable, CODES per variable, STUB, HEADING, DATA) of a PC-Axis file (ANSI = cp1252)."""
    text = path.read_bytes().decode("cp1252")
    head, data = text.split("DATA=", 1)
    keys = {}
    for m in re.finditer(r'^([A-Z-]+)(?:\("([^"]*)"\))?=(.*?);\s*$', head, re.M | re.S):
        keys[(m.group(1), m.group(2))] = re.findall(r'"([^"]*)"', m.group(3).replace('"\n"', ""))
    values = {k[1]: v for k, v in keys.items() if k[0] == "VALUES"}
    codes = {k[1]: v for k, v in keys.items() if k[0] == "CODES"}
    nums = [float(x) if x not in ('"-"', '".."', "-", "..") else 0.0 for x in data.replace(";", " ").split()]
    return values, codes, keys[("STUB", None)], keys[("HEADING", None)], nums


def table(rows: str, cols: str) -> tuple[pd.DataFrame, list[str]]:
    """(wide frame: index = region code ('00' / 'CA00' = Spain), columns = Spanish categories incl. TOTAL;
    English labels in the same column order)."""
    values, codes, (stub,), (heading,), nums = read_px(RAW / f"{rows}_{cols}.px")
    values_en, codes_en, (stub_en,), (heading_en,), nums_en = read_px(RAW / f"{rows}_{cols}_en.px")
    if nums != nums_en or codes[stub] != codes_en[stub_en] or len(values[heading]) != len(values_en[heading_en]):
        raise ValueError(f"{rows} x {cols}: Spanish and English editions differ")
    nr, nc = len(values[stub]), len(values[heading])
    if len(nums) != nr * nc:
        raise ValueError(f"{rows} x {cols}: {len(nums)} cells, expected {nr} x {nc}")
    wide = pd.DataFrame([nums[i * nc:(i + 1) * nc] for i in range(nr)], index=codes[stub], columns=values[heading])
    return wide, values_en[heading_en]


def known_english() -> dict[str, str]:
    """English names of the other INE Spain sources (config/categories.yaml), by original Spanish name."""
    if not CATEGORIES_FILE.is_file():
        return {}
    cfg = yaml.safe_load(CATEGORIES_FILE.read_text(encoding="utf-8")) or {}
    out = {}
    for sid in ("espana/ine_ecp", "espana/ine_ecp_timeline", "espana/ine_censo_anual"):
        for entries in (cfg.get(sid) or {}).values():
            for e in entries or []:
                if e.get("en") and e.get("original"):
                    out.setdefault(e["original"], e["en"])
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    prov_nuts3, nuts = ecp.geography()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("ES_")]
    prov_nuts2 = dict(zip(lau["lau_id"].str[3:5], lau["nuts3"].str[:4]))
    known = known_english()
    rows, labels = [], {}
    for variable, col in VARIABLES.items():
        prov, en = table("PROVINCIA", col)
        ccaa, en_c = table("CCAA", col)
        if list(prov.columns) != list(ccaa.columns) or en != en_c:
            raise ValueError(f"{variable}: categories differ between the two tables")
        total = [c for c in prov.columns if c.startswith("TOTAL")]
        if len(total) != 1 or prov.columns[0] != total[0]:
            raise ValueError(f"{variable}: total column {total}")
        cats = list(prov.columns[1:])
        labels[variable] = {c: known.get(c, EN_FIXES.get(c, e)) for c, e in zip(cats, en[1:])}
        for name, w in (("provinces", prov), ("communities", ccaa)):
            bad = (w[cats].sum(axis=1) - w[total[0]]).abs()
            if bad.max() > 0:
                raise ValueError(f"{variable} {name}: categories do not add up to the total in {list(bad[bad > 0].index)}")
        p = prov.drop(index="00")[cats]
        c = ccaa.drop(index="CA00")[cats]
        if (p.sum() - prov.loc["00", cats]).abs().max() or (c.sum() - prov.loc["00", cats]).abs().max():
            raise ValueError(f"{variable}: provinces or communities do not add up to Spain")
        if len(p) != 52 or len(c) != 19:
            raise ValueError(f"{variable}: {len(p)} provinces, {len(c)} communities")
        # communities -> NUTS 2: the NUTS 2 region whose provinces add up exactly to the community, category by category
        n2 = p.groupby(p.index.map(prov_nuts2)).sum()
        ccaa_nuts2 = {}
        for code, s in c.iterrows():
            hit = [n for n, t in n2.iterrows() if (t - s).abs().max() == 0]
            if len(hit) != 1:
                raise ValueError(f"{variable}: community {code} matches NUTS 2 {hit}")
            ccaa_nuts2[code] = hit[0]
        if len(set(ccaa_nuts2.values())) != 19:
            raise ValueError(f"{variable}: two communities on one NUTS 2 region")
        parts = [("NUTS0", prov.loc[["00"], cats].rename(index={"00": "ES"})),
                 ("NUTS2", c.rename(index=ccaa_nuts2)),
                 ("NUTS3", p.loc[[k for k in p.index if k in prov_nuts3]].rename(index=prov_nuts3))]
        for level, frame in parts:
            for rid, s in frame.iterrows():
                s = s[s > 0]
                tot = s.sum()
                rows += [dict(region_id=rid, level=level, boundary_version=BOUNDARY, year=YEAR, layer=LAYER,
                              variable=variable, category=k, value=float(v), share=v / tot, source_id=SOURCE_ID)
                         for k, v in s.items()]
    covered = {(r["level"], r["variable"], r["region_id"]) for r in rows}
    for variable in VARIABLES:
        for lv in ("NUTS0", "NUTS2", "NUTS3"):
            rows += [dict(region_id=rid, level=lv, boundary_version=BOUNDARY, year=YEAR, layer=LAYER,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in nuts.loc[nuts["level"] == lv, "region_id"] if (lv, variable, rid) not in covered]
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
