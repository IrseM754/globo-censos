r"""Download Irish Census 1991, 1996, 2002, 2006, 2011 and 2016 tables by county (CSO PxStat), for the timeline
(QUESTIONS.md Q84; 1996 and 1991 = the last censuses before 2001, shown at the timeline's first year, 2000: Q125).

  1996  A0427  population usually resident in the State by sex, birthplace and county of usual residence
               (the 1996 census asked neither nationality nor religion)
  1991  B1203  "Population for relevant censuses" by province or county and religion, 1891 to 2002 (table of the
               2002 census volume; the 1991 column is used: religion was asked in 1991, not in 1996)

  2002  B0436  population usually resident and present in the State by sex, county and nationality
        B0442  ... by sex, birthplace (countries and groups) and province or county
        B1206  population by sex, province, county or city and religion
        B1105  population aged 3 years and over by sex, ability to speak Irish and province, county or city
  2006  C0501  population usually resident and present in the State by sex, ethnic or cultural background and
               province, county or city
        C1307  population by sex, province, county or city and religion
        C0905  population aged 3 years and over by sex, ability to speak Irish and province, county or city
        C1315  population usually resident and present in the State by sex, birthplace and religion (State only)
        C1317  ... by religion and nationality (State only)
  2011 and 2016 (one table, both years)
        E7002  population usually resident and present in the State by sex, county of usual residence, nationality
        E7050  ... by sex, aggregate town or rural area, birthplace and county of usual residence
(Ethnicity and religion by county for 2011/2016 come from the SAPS county tables, download_cso_ireland_timeline.py.)
The CSO publishes no 2006 table of nationality or birthplace by county on PxStat, only for the State (C1315 and
C1317, crossed with religion: the "All religions" figures are used), and no 2002/2006 table on today's local
electoral areas.
JSON-stat 2.0 from the PxStat RESTful API (no key). CC BY 4.0 (CSO copyright policy): raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_cso_ireland_census_timeline.py
Writes data/raw/eire/cso_census_timeline/<table>.json + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "eire" / "cso_census_timeline"
API = "https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/{table}/JSON-stat/2.0/en"
TABLES = ["A0427", "B1203", "B0436", "B0442", "B1206", "B1105", "C0501", "C1307", "C0905", "C1315", "C1317", "E7002", "E7050"]

SOURCE_MD = """# CSO — Census of Population 1991, 1996, 2002, 2006, 2011 and 2016, tables by county (PxStat)

- **API**: {api}
- **Tables**: {tables}
  (1996: birthplace by county of usual residence, A0427; 1991: religion by county, the 1991 column of B1203
  "Population for relevant censuses", 1891 to 2002; 2002: nationality, birthplace, religion, ability to speak Irish; 2006: ethnic or cultural background, religion,
  ability to speak Irish; by province, county or city; 2011 and 2016: nationality (E7002) and birthplace (E7050)
  by county of usual residence, the 2014 local authorities).
- **Download date**: {date}
- **Licence**: CSO copyright policy, https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ (CC BY 4.0). Source
  to cite: Central Statistics Office, Census of Population 1991 / 1996 / 2002 / 2006 / 2011 / 2016. Raw files versioned.
- **Reference dates**: census night 21 April 1991, 28 April 1996, 28 April 2002, 23 April 2006, 10 April 2011 and 24 April 2016. Nationality, birthplace and ethnicity:
  population usually resident and present in the State; religion: whole population (de facto); ability to speak
  Irish: population aged 3 years and over.
- **Use**: older figures for the timeline (QUESTIONS.md Q84, Q125).
- **Files**:
{files}
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    files = []
    for t in TABLES:
        r = requests.get(API.format(table=t), timeout=300, headers={"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"})
        r.raise_for_status()
        if not r.content.lstrip().startswith(b'{"class":"dataset"'):
            raise ValueError(f"{t}: not a JSON-stat dataset")
        (RAW / f"{t}.json").write_bytes(r.content)
        files.append(f"  - `{t}.json` ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(t, len(r.content), "bytes")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(api=API.format(table="<table>"), tables=", ".join(TABLES),
                                                    date=dt.date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
