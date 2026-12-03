r"""Download the 2001 Census (England and Wales) tables on ethnic group, religion and country of birth from the Nomis
API (ONS), for the timeline (QUESTIONS.md Q84).

The 2001 counterparts of the 2011 tables of download_nomis_ew_timeline.py:
  KS006 Ethnic group          NM_1606_1  (dimension C_ETHPUK11)
  KS007 Religion              NM_1607_1  (dimension C_RELPUK11)
  UV008 Country of birth      NM_1641_1  (dimension C_COB; more detailed than KS005, same population)
The 2001 census of England and Wales did not ask about main language or passports held, so there is no 2001
counterpart of those modes.

Geographies: TYPE486 ("pre-2009 local authorities: district / unitary" = the 376 districts and unitary authorities
of the 2001 census), TYPE480 (the 9 English regions and Wales) and TYPE499 (countries: England and Wales,
England, Wales; the published England total for the UK nation level, QUESTIONS.md Q122); value measure.

To decide which of today's local authorities (UKLAD2023) are whole unions of 2001 districts, the script also saves:
  - KS001 (NM_1634_1) "All people" at TYPE486 and at TYPE464 (local authorities prior to April 2015, which Nomis
    fills with 2001 figures aggregated from 2001 output areas);
  - for each TYPE464 authority whose code is not a 2001 district code, the list of 2001 districts Nomis files
    under it (`geography=<id>TYPE486`), with their KS001 totals;
  - the Nomis codelists of the three category dimensions (parent/child structure of the categories);
  - two ONS Open Geography Portal lookups: Local Authority District (2011) to (2021) in England and Wales, and
    (2022) to (2023) in the UK.
OGL v3.0: raw files versioned (~1 MB).

Usage:  .venv\Scripts\python.exe pipeline/download_ons_census2001_timeline.py
Writes data/raw/uk/ons_census2001_timeline/*.csv|json + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_nomis_ew as base  # noqa: E402

RAW = schema.RAW_DIR / "uk" / "ons_census2001_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
TABLES = {"KS006": ("NM_1606_1", "c_ethpuk11", "Ethnic group"),
          "KS007": ("NM_1607_1", "c_relpuk11", "Religion"),
          "UV008": ("NM_1641_1", "c_cob", "Country of birth")}
GEOGRAPHIES = {"TYPE486": "pre-2009 local authorities: district / unitary (2001 census geography)",
               "TYPE480": "regions", "TYPE499": "countries"}
KS001 = "NM_1634_1"
GEO_EW = "2092957703"
ARCGIS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services"
LOOKUPS = {"LAD11_LAD21_EW_LU.json": "LAD11_LAD21_EW_LU", "LAD22_LAD23_UK_LU.json": "LAD22_LAD23_UK_LU_v1"}

SOURCE_MD = """# ONS — 2001 Census (England and Wales): ethnic group, religion, country of birth (via Nomis)

- **Page**: https://www.nomisweb.co.uk/sources/census_2001 (2001 Census key statistics KS006, KS007 and univariate
  table UV008, Office for National Statistics, served by Nomis); API documentation
  https://www.nomisweb.co.uk/api/v01/help
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (Nomis: free for publication). Source to cite: Office for National
  Statistics, 2001 Census, via Nomis; ONS Open Geography Portal lookups: Source: Office for National Statistics
  licensed under the Open Government Licence v.3.0. Raw files versioned.
- **Reference date**: census day 29 April 2001 (all people = usually resident population).
- **Disclosure control**: Nomis notes "Figures have been randomly adjusted to avoid the release of confidential
  data" (2001 small cell adjustment); the published cells of every area still add up to the published total.
- **Layout**: Nomis CSV (selected columns), one row per geography × cell; `GEOGRAPHY_CODE` = GSS code of the 2001
  district (pre-2009 authorities) or region; `<DIM>` / `<DIM>_NAME` = category code and label as published (code 0 =
  the total); `OBS_VALUE` = count. `KS001_children_<code>.csv`: the 2001 districts Nomis files under the TYPE464
  authority `<code>`. `codelist_<dim>.json`: Nomis SDMX codelist (with `parentcode`). Lookups: ArcGIS JSON
  (`features[].attributes`).
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
{files}
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=600)
    r.raise_for_status()
    time.sleep(1)
    return r.content


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    base.HEADERS = HEADERS
    urls, files = [], []

    def save(name: str, content: bytes, desc: str, url: str) -> None:
        (RAW / name).write_bytes(content)
        urls.append(f"  - {desc}: {url}")
        files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        print(name, len(content), "bytes")

    for table, (ds, dim, title) in TABLES.items():
        for geo, geo_name in GEOGRAPHIES.items():
            url = (f"{base.API}/{ds}.data.csv?date=latest&geography={GEO_EW}{geo}&measures=20100"
                   f"&select=date,geography_code,geography_name,{dim},{dim}_name,measures,obs_value,"
                   f"record_offset,record_count")
            save(f"{table}_{geo}.csv", base.fetch_all(url), f"{table} {title}, {geo_name}",
                 f"{url} (pages of {base.PAGE} rows, `&recordoffset=`)")
        url = f"{base.API}/{ds}/{dim}.def.sdmx.json"
        save(f"codelist_{dim}.json", get(url), f"{table} category codelist", url)

    sel = "&measures=20100&cell=0&select=date,geography_code,geography_name,cell_name,obs_value"
    for geo, geo_name in (("TYPE486", "pre-2009 local authorities"), ("TYPE464", "local authorities prior to "
                                                                                "April 2015")):
        url = f"{base.API}/{KS001}.data.csv?date=latest&geography={GEO_EW}{geo}{sel}"
        save(f"KS001_{geo}.csv", get(url), f"KS001 All people, {geo_name}", url)
    district_codes = {line.split(b",")[1].strip(b'"') for line in (RAW / "KS001_TYPE486.csv").read_bytes()
                      .splitlines()[1:]}
    geo_def = json.loads(get(f"{base.API}/{KS001}/geography/{GEO_EW}TYPE464.def.sdmx.json"))
    for code in geo_def["structure"]["codelists"]["codelist"][0]["code"]:
        gss = next(a["annotationtext"] for a in code["annotations"]["annotation"] if a["annotationtitle"] == "GeogCode")
        if gss.encode() in district_codes:
            continue
        url = f"{base.API}/{KS001}.data.csv?date=latest&geography={code['value']}TYPE486{sel}"
        save(f"KS001_children_{gss}.csv", get(url),
             f"2001 districts filed by Nomis under {gss} {code['description']['value']} (TYPE464 id {code['value']})",
             url)

    for name, service in LOOKUPS.items():
        url = f"{ARCGIS}/{service}/FeatureServer/0/query?where=1%3D1&outFields=*&returnGeometry=false&f=json"
        content = get(url)
        if json.loads(content).get("exceededTransferLimit"):
            raise ValueError(f"{service}: more records than one page")
        save(name, content, f"ONS lookup {service}", url)

    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(urls="\n".join(urls), date=dt.date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
