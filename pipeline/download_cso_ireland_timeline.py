r"""Download older Irish census figures (Small Area Population Statistics, CSO PxStat), for the timeline
(QUESTIONS.md Q84).

  2016, retabulated by the CSO on the 2019 local electoral areas (the LEAs of the 2022 SAPS = LAU 2024):
    SAP2016T2T2LEA19  ethnic or cultural background
    SAP2016T2T4LEA19  religion
    SAP2016T2T1LEA19  birthplace and nationality
    (the CSO publishes no figures for 30 of the 166 LEAs, e.g. all of County Cork: left empty in the tables)
  2016, by county: SAP2016T2T2CTY, SAP2016T2T4CTY (ethnicity, religion)
  2011, by county (34 administrative counties and cities; no table on today's LEAs):
    SAP2011T2T2CTY    ethnic or cultural background
    SAP2011T2T4CTY    religion
JSON-stat 2.0 from the PxStat RESTful API (no key). CC BY 4.0 (CSO copyright policy, as for the 2022 SAPS): raw files
versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_cso_ireland_timeline.py
Writes data/raw/eire/cso_saps2022_timeline/<table>.json + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "eire" / "cso_saps2022_timeline"
API = "https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/{table}/JSON-stat/2.0/en"
TABLES = ["SAP2016T2T2LEA19", "SAP2016T2T4LEA19", "SAP2016T2T1LEA19", "SAP2016T2T2CTY", "SAP2016T2T4CTY",
          "SAP2011T2T2CTY", "SAP2011T2T4CTY"]

SOURCE_MD = """# CSO — Census of Population 2016 and 2011, Small Area Population Statistics (PxStat), older years

- **API**: {api}
- **Tables**: {tables}
  (2016 retabulated on the 2019 local electoral areas; 2011 by administrative county / city).
- **Download date**: {date}
- **Licence**: CSO copyright policy, https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ (CC BY 4.0). Source
  to cite: Central Statistics Office, Census of Population 2016 / 2011, Small Area Population Statistics.
  Raw files versioned.
- **Reference dates**: census night 24 April 2016 and 10 April 2011 (usually resident population).
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
{files}
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    files = []
    for t in TABLES:
        r = requests.get(API.format(table=t), timeout=300, headers={"User-Agent": "census-globe-pipeline"})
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
