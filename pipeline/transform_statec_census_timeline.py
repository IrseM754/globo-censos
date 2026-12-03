"""Luxembourg, STATEC census tables by citizenship and by country of birth (download_statec_census_timeline.py) ->
common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/luxembourg/statec_census_timeline/{DF_B1753.csv, DF_B1754.csv, DSD_CENSUS_HIST.structure.xml}
Writes  data/processed/luxembourg_statec_census_timeline.csv and the .labels_en.json sidecar

Censuses of 1 March 1991 (the last official figures up to 2000: first step of the timeline, QUESTIONS.md Q125),
15 February 2001 and 1 February 2011, Luxembourg as a whole, sex = total (the dataflows have no regional
dimension). Luxembourg is one region at every NUTS level (LU = LU00 = LU000, NUTS 2024): the same figures are written
for the three, as in transform_statec_luxembourg.py. Eurostat's national series has no figures for Luxembourg in 2001
or 2011 (europa/eurostat_migr_pop_timeline marks them 'no data'), so nothing here overlaps another source.

  culture/citizenship_country   DF_B1753 (CITIZEN): Luxembourgish + Foreign = Total (checked). Under Foreign STATEC
                                lists Portuguese, French, Italian, Belgian, German, Stateless and Not stated; the
                                foreigners not listed are the explicit residual "Other foreign citizenship (not listed
                                separately)" = Foreign - the listed codes (a difference of published figures).
  culture/country_of_birth      DF_B1754 (C_BIRTH): Luxembourg (NAT) + Foreign = Total (checked); under Foreign the
                                table lists Belgium, Germany, France, Italy and Portugal; the rest of Foreign is the
                                residual "Other foreign country of birth (not listed separately)". The code "Not
                                stated" (UNK) is also published, but NAT + Foreign already add up to the total and the
                                code list puts UNK under the total, not under Foreign, so its place is unknown: it is
                                left out of the partition (it is inside one of the two published parts, never added).
`category` = the English name of the code in STATEC's code list (CL_CITIZEN, CL_POB), as published (STATEC publishes
LUSTAT in French, English and German; the existing STATEC source uses the English names too); sidecar = same names.
"""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "luxembourg/statec_census_timeline"
RAW = schema.RAW_DIR / "luxembourg" / "statec_census_timeline"
OUT = schema.PROCESSED_DIR / "luxembourg_statec_census_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "luxembourg_statec_census_timeline.labels_en.json"
YEARS = (1991, 2001, 2011)     # 1991: what Luxembourg shows at the first step of the timeline (Q125)
LAYER, VERSION = "culture", "NUTS2024"
REGIONS = {"NUTS0": "LU", "NUTS2": "LU00", "NUTS3": "LU000"}
# file -> (variable, dimension, code list, national code, listed foreign codes, codes left out, residual name)
TABLES = {
    "DF_B1753.csv": ("citizenship_country", "CITIZEN", "CL_CITIZEN", "LU",
                     ["PT", "FR", "IT", "BE", "DE", "STLS", "UNK"], [],
                     "Other foreign citizenship (not listed separately)"),
    "DF_B1754.csv": ("country_of_birth", "C_BIRTH", "CL_POB", "NAT",
                     ["BE", "DE", "FR", "IT", "PT"], ["UNK"],
                     "Other foreign country of birth (not listed separately)"),
}
TOTAL, FOREIGN = "_T", "FOR"
NS = {"s": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/structure",
      "c": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common"}
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def have_raw() -> bool:
    return all((RAW / f).is_file() for f in [*TABLES, "DSD_CENSUS_HIST.structure.xml"])


def english_names(codelist: str) -> dict[str, str]:
    root = ET.parse(RAW / "DSD_CENSUS_HIST.structure.xml").getroot()
    for cl in root.iter(f"{{{NS['s']}}}Codelist"):
        if cl.get("id") == codelist:
            return {c.get("id"): next(n.text.strip() for n in c.findall("c:Name", NS) if n.get(XML_LANG) == "en")
                    for c in cl.findall("s:Code", NS)}
    raise ValueError(f"code list {codelist} not in the structure file")


def transform() -> tuple[pd.DataFrame, dict]:
    rows, labels = [], {}
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    for name, (variable, dim, codelist, national, listed, left_out, residual) in TABLES.items():
        names = english_names(codelist)
        df = pd.read_csv(RAW / name, dtype=str, keep_default_na=False)
        if set(df["SEX"]) != {"_Z"}:
            raise ValueError(f"{name}: unexpected SEX codes {set(df['SEX'])}")
        df = df[df["TIME_PERIOD"].astype(int).isin(YEARS)]
        lab = labels.setdefault(variable, {})
        for year in YEARS:
            d = df[df["TIME_PERIOD"].astype(int) == year]
            if d[dim].duplicated().any():
                raise ValueError(f"{name} {year}: duplicate codes")
            v = {c: int(x) for c, x in zip(d[dim], d["OBS_VALUE"])}
            unknown = set(v) - {TOTAL, FOREIGN, national, *listed, *left_out}
            if unknown:
                raise ValueError(f"{name} {year}: unexpected codes {sorted(unknown)}")
            total = v[TOTAL]
            if v[national] + v[FOREIGN] != total:
                raise ValueError(f"{name} {year}: national + foreign != total")
            rest = v[FOREIGN] - sum(v[c] for c in listed)
            if rest < 0:
                raise ValueError(f"{name} {year}: listed foreign codes exceed Foreign")
            items = {names[national]: v[national], **{names[c]: v[c] for c in listed}, residual: rest}
            lab.update({k: k for k in items})
            for level, rid in REGIONS.items():
                rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                              variable=variable, category=c, value=x, share=x / total, source_id=SOURCE_ID)
                         for c, x in items.items() if x]
    covered = {(r["variable"], r["year"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, *_ in TABLES.values() for year in YEARS for level in REGIONS
            for rid in nuts.loc[nuts["level"] == level, "region_id"] if (variable, year, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows")
    print(d[d["level"] == "NUTS0"].groupby(["variable", "year", "category"])["value"].sum().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
