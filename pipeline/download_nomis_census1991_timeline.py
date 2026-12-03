r"""Download the 1991 Census (Great Britain) tables on ethnic group and country of birth from the Nomis API, for the
first year of the timeline (QUESTIONS.md Q125: at 2000 every country shows its last census up to then; Q84).

The 1991 census is the newest census of the United Kingdom before 2001. Nomis (run for the Office for National
Statistics) serves two 1991 Census datasets for Great Britain:
  NM_520_1  "Ethnic Group"      (dimension CELL)
  NM_583_1  "Country of Birth"  (dimension C_COB)
Religion was not asked in Great Britain in 1991, nor ethnic group in Northern Ireland; Northern Ireland is not in
these datasets.

Geographies saved: TYPE499 (countries: Great Britain, England, Wales, Scotland, England and Wales) and TYPE480
(regions: the 9 English regions, Wales and Scotland, as Nomis publishes the 1991 figures for them); value measure.
Local authorities are not downloaded: Nomis files the 1991 figures under later authorities from 1991 wards, and no
official list says which of today's authorities are exact unions of 1991 areas.
Also saved: the Nomis codelists of the two category dimensions and the dataset definitions (titles, notes).
OGL v3.0: raw files versioned (small).

Usage:  .venv\Scripts\python.exe pipeline/download_nomis_census1991_timeline.py
Writes data/raw/uk/nomis_census1991_timeline/*.csv|json + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "uk" / "nomis_census1991_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
API = "https://www.nomisweb.co.uk/api/v01/dataset"
TABLES = {"ethnic_group": ("NM_520_1", "cell", "Ethnic Group"),
          "country_of_birth": ("NM_583_1", "c_cob", "Country of Birth")}
GEOGRAPHIES = {"TYPE499": "countries", "TYPE480": "regions"}
GEO_GB = "2092957698"

SOURCE_MD = """# 1991 Census (Great Britain): ethnic group, country of birth (via Nomis)

- **Page**: https://www.nomisweb.co.uk/sources/census_1991 (1991 Census datasets "Ethnic Group", NM_520_1, and
  "Country of Birth", NM_583_1, served by Nomis for the Office for National Statistics; the 1991 Census was taken
  by OPCS in England and Wales and by the General Register Office for Scotland); API documentation
  https://www.nomisweb.co.uk/api/v01/help
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (Nomis: free for publication). Source to cite: Office for National
  Statistics, 1991 Census, via Nomis (Crown copyright). Raw files versioned.
- **Reference date**: census day 21 April 1991 (all residents).
- **Layout**: Nomis CSV (selected columns), one row per geography x cell; `GEOGRAPHY_CODE` = GSS code of the country
  or region; `<DIM>` / `<DIM>_NAME` = category code and label as published (code 0 = the total); `OBS_VALUE` =
  count. Ethnic group: code 100 = the three published sub-totals (Black, Asian, Chinese/Other), code 11 = "Born in
  Ireland" (a count of its own, not one of the ethnic groups). The two datasets publish different totals (the
  country-of-birth one is lower), as served by Nomis. `codelist_<dim>.json`: Nomis SDMX codelist;
  `definition_<dataset>.json`: dataset definition.
- **Coverage**: Great Britain (England, Wales, Scotland). Northern Ireland is not in these datasets.
- **Use**: figures of the last census before 2001 for the timeline (QUESTIONS.md Q125, Q84); transform:
  `pipeline/transform_nomis_census1991_timeline.py`.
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
    urls, files = [], []

    def save(name: str, content: bytes, desc: str, url: str) -> None:
        (RAW / name).write_bytes(content)
        urls.append(f"  - {desc}: {url}")
        files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        print(name, len(content), "bytes")

    for table, (ds, dim, title) in TABLES.items():
        for geo, geo_name in GEOGRAPHIES.items():
            url = (f"{API}/{ds}.data.csv?date=latest&geography={GEO_GB}{geo}&measures=20100"
                   f"&select=date,geography_code,geography_name,{dim},{dim}_name,measures,obs_value,obs_status_name,"
                   f"record_offset,record_count")
            content = get(url)
            lines = content.decode("utf-8").splitlines()
            if len(lines) < 2 or int(lines[1].rsplit(",", 1)[1]) != len(lines) - 1:
                raise ValueError(f"{table} {geo}: incomplete page")
            save(f"{table}_{geo}.csv", content, f"{title}, {geo_name}", url)
        url = f"{API}/{ds}/{dim}.def.sdmx.json"
        save(f"codelist_{dim}.json", get(url), f"{title} category codelist", url)
        url = f"{API}/{ds}.def.sdmx.json"
        save(f"definition_{ds}.json", get(url), f"{title} dataset definition", url)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(urls="\n".join(urls), date=dt.date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
