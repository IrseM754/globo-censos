"""Lithuania annual population statistics from the population register (Statistics Lithuania SDMX, indicator S3R167
"Resident population at the beginning of the year") -> common format.

Reads   data/raw/lietuva/lsd_register/*.xml   (download_lsd_lithuania_register.py)
Writes  data/processed/lietuva_lsd_register.csv and the .labels_en.json sidecar

Dataflows (latest year present in all three; sex = total, age = total, Human Development Index group = total):
  S3R167_M3010215_1  ethnicity          -> culture/ethnicity
  S3R167_M3010216    citizenship        -> culture/citizenship_country
  S3R167_M3010222    country of birth   -> culture/country_of_birth

QUESTIONS.md Q48: the newest official figure wins where it is published. These tables are published for the whole
country only, so they are used for NUTS 0 LT alone (NUTS 1 LT0 is not in the catalogue; the NUTS 2 regions, counties
and municipalities keep the 2021 census, and a register figure is never spread over smaller units). The census
ethnicity of the country (extended nomenclature) is therefore no longer written by transform_lsd_lithuania.py.
Country of birth and citizenship by country are also published by the Eurostat Census 2021 hub (NUTS 2021), so
build_dev_geojson.py gives them the "__national" suffix (own modes, never merged).

`category` = Lithuanian label as published; English label -> sidecar: the English name the 2021 census tables give to the
same Lithuanian label (config/categories.yaml, source lietuva/lsd_census2021, e.g. "Lenkai" -> "Poles", so both
sources read alike),
else the English name of the code in the register codelist, with its errata corrected from the Lithuanian name
(EN_FIXES). The
total item (TOT / PP / TOT_gimimo) is not a category. "Population with more than one citizenship" is its own item of
the citizenship partition (the single citizenships plus it add up to the total; checked). Cells flagged
`konfidencialus` (confidential) are never filled: the difference published total - published categories is the
residual "Not published (confidential)" (QUESTIONS.md Q16 = B); `nebuvo` (category not applicable) = 0. Without
confidential cells the categories must add up exactly to the total. Shares = value / published total. Every other
NUTS 0 region of the NUTS 2024 catalogue gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "lietuva/lsd_register"
RAW = schema.RAW_DIR / "lietuva" / "lsd_register"
OUT = schema.PROCESSED_DIR / "lietuva_lsd_register.csv"
LABELS_OUT = schema.PROCESSED_DIR / "lietuva_lsd_register.labels_en.json"
REGION = ("LT", "NUTS0", "NUTS2024")
NS = {"g": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic",
      "s": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/structure",
      "c": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common"}
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
YEAR_DIM = "LAIKOTARPIS"
# Dimensions fixed to their total.
FIXED = {"Lytis": "0", "Demogr_amziaus_grM1412": "g000g999", "indeksas_M3010216": "0"}
# dataflow -> (structure id, layer, variable, category dimension, total code)
TABLES = {
    "S3R167_M3010215_1": ("M3010215_1", "culture", "ethnicity", "tautybeM3010215", "TOT"),
    "S3R167_M3010216": ("M3010216", "culture", "citizenship_country", "salisM3010216", "PP"),
    "S3R167_M3010222": ("M3010222", "culture", "country_of_birth", "salisM301022", "TOT_gimimo"),
}
CATEGORIES = schema.ROOT / "config" / "categories.yaml"
CENSUS_SOURCE = "lietuva/lsd_census2021"
# Published English names that contradict or garble the Lithuanian name of the same code: Lithuanian -> English.
EN_FIXES = {
    "Sakartvelas": "Georgia",                  # published en "Sakartwell"
    "Gyventojai, turintys daugiau nei vieną pilietybę": "Population with more than one citizenship",  # "Populationwith"
    "Kirgizijos Respublika": "Kyrgyz Republic",  # published en "Kyrgyz, Republic"
}


def clean(s: str | None) -> str:
    return " ".join((s or "").split())


def codelist(path: Path, cl_id: str) -> dict[str, dict[str, str]]:
    """{code: {lang: name}} of one codelist."""
    for cl in ET.parse(path).getroot().iter(f"{{{NS['s']}}}Codelist"):
        if cl.get("id") == cl_id:
            return {code.get("id"): {n.get(XML_LANG): clean(n.text) for n in code.findall("c:Name", NS)}
                    for code in cl.findall("s:Code", NS)}
    raise ValueError(f"codelist {cl_id} not in {path.name}")


def observations(flow: str, cat: str) -> dict[int, dict[str, tuple[float | None, str | None]]]:
    """{year: {category code: (value, OBS_STATUS)}} with the FIXED dimensions at their total."""
    out: dict[int, dict] = {}
    for _, obs in ET.iterparse(RAW / f"{flow}.data.xml"):
        if obs.tag != f"{{{NS['g']}}}Obs":
            continue
        key = {v.get("id"): v.get("value") for v in obs.find("g:ObsKey", NS)}
        if all(key.get(d, v) == v for d, v in FIXED.items()):
            raw = obs.find("g:ObsValue", NS).get("value")
            attrs = {v.get("id"): v.get("value") for v in obs.iterfind("g:Attributes/g:Value", NS)}
            cells = out.setdefault(int(key[YEAR_DIM]), {})
            if key[cat] in cells:
                raise ValueError(f"{flow} {key}: duplicate observation")
            cells[key[cat]] = (None if raw in (None, "", "NaN") else float(raw), attrs.get("OBS_STATUS"))
        obs.clear()
    return out


def partition(flow: str, cells: dict, total_code: str) -> list[tuple[str, float]]:
    """[(category code or the confidential residual, value)] adding up exactly to the published total."""
    total, _ = cells[total_code]
    if total is None:
        raise ValueError(f"{flow}: total not published")
    out, confidential = [], False
    for code, (value, status) in cells.items():
        if code == total_code:
            continue
        if value is None:
            if status == "nebuvo":
                continue
            if status != "konfidencialus":
                raise ValueError(f"{flow} {code}: no value, status {status!r}")
            confidential = True
            continue
        out.append((code, value))
    residual = total - sum(v for _, v in out)
    if residual < 0 or (residual and not confidential):
        raise ValueError(f"{flow}: categories do not add up to the total (difference {residual})")
    if residual:
        out.append((schema.NOT_PUBLISHED_CONFIDENTIAL, residual))
    return out


def transform() -> tuple[pd.DataFrame, dict, dict]:
    data = {flow: observations(flow, t[3]) for flow, t in TABLES.items()}
    years = [set(d) for d in data.values()]
    year = max(set.intersection(*years))
    census = (yaml.safe_load(CATEGORIES.read_text(encoding="utf-8")) or {}).get(CENSUS_SOURCE, {})
    census_en = {var: {e["original"]: e["en"] for e in items if e.get("en")} for var, items in census.items()}
    rows, labels, report = [], {}, {}
    totals = set()
    rid, lvl, bv = REGION
    for flow, (dsd, layer, variable, cat, total_code) in TABLES.items():
        names = codelist(RAW / f"{dsd}.structure.xml", cat)
        cells = data[flow][year]
        total = cells[total_code][0]
        totals.add(total)
        part = partition(flow, cells, total_code)
        report[flow] = next((v for c, v in part if c == schema.NOT_PUBLISHED_CONFIDENTIAL), 0)
        for code, value in part:
            if code == schema.NOT_PUBLISHED_CONFIDENTIAL:
                category = code
            else:
                category = names[code]["lt"]
                labels.setdefault(variable, {})[category] = (
                    census_en.get(variable, {}).get(category) or EN_FIXES.get(category)
                    or names[code].get("en") or category)
            if value:
                rows.append(dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=layer,
                                 variable=variable, category=category, value=value, share=value / total,
                                 source_id=SOURCE_ID))
    if len(totals) != 1:
        raise ValueError(f"country totals differ between tables: {totals}")
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    others = [r for r in nuts.loc[nuts["level"] == lvl, "region_id"] if r != rid]
    for _, layer, variable, _, _ in TABLES.values():
        rows += [dict(region_id=r, level=lvl, boundary_version=bv, year=year, layer=layer, variable=variable,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for r in others]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels, report


def main() -> int:
    df, labels, report = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; categories",
          d.groupby("variable")["category"].nunique().to_dict())
    print("confidential residual per table:", report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
