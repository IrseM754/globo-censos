"""Download the Slovenian census of 31 March 1991 tables republished by SURS on SiStat (PxWeb), for the first
position of the timeline (year 2000; QUESTIONS.md Q125).

Tables (https://pxweb.stat.si/SiStatData, section "Census 2002 > comparisons with earlier censuses"):
  05W1605S  population by ethnic affiliation, Slovenia, censuses 1953, 1961, 1971, 1981, 1991, 2002
  05W1606S  population by religion and type of settlement, Slovenia, censuses 1991, 2002
  05W1607S  population by mother tongue, Slovenia, censuses 1991, 2002
  0556502S  population by ethnic affiliation, municipalities, Slovenia, census 1991
Each table is downloaded whole as JSON-stat 2 (English API; the codes are language-independent) together with its
English and Slovenian metadata (the Slovenian labels are the published category names).

Usage:  .venv\\Scripts\\python.exe pipeline/download_surs_slovenia_census1991_timeline.py
Writes data/raw/eslovenia/surs_census1991_timeline/{<table>.json, <table>.meta.json, <table>.meta.sl.json, SOURCE.md}.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

API = "https://pxweb.stat.si/SiStatData/api/v1/{lang}/Data/{table}.px"
OUT_DIR = schema.RAW_DIR / "eslovenia" / "surs_census1991_timeline"
TABLES = {
    "05W1605S": "population by ethnic affiliation, Slovenia, censuses 1953-2002",
    "05W1606S": "population by religion and type of settlement, Slovenia, censuses 1991 and 2002",
    "05W1607S": "population by mother tongue, Slovenia, censuses 1991 and 2002",
    "0556502S": "population by ethnic affiliation, municipalities, census 1991",
}

SOURCE_MD = """# SURS — Census 1991 figures republished on SiStat (ethnic affiliation, religion, mother tongue) (timeline)

- **Publisher**: Statistical Office of the Republic of Slovenia (SURS), SiStat database.
- **API**: https://pxweb.stat.si/SiStatData/api/v1/en/Data/<table>.px (PxWeb; whole table as JSON-stat 2; metadata
  in English `<table>.meta.json` and Slovenian `<table>.meta.sl.json`).
- **Tables**:
{tables}
- **Download date**: {date}
- **Licence**: SURS data are published under Creative Commons Attribution 4.0 International (CC BY 4.0), as for the
  other SiStat sources of this project (see data/raw/eslovenia/surs_census2002/SOURCE.md). Source to cite:
  Statistical Office of the Republic of Slovenia.
- **Reference date**: census of 31 March 1991 (year "1991" of the comparison tables). The municipal table gives the
  1991 census by the 192 municipalities of the 2002 census.
- **Use**: 1991 figures for the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_surs_slovenia_census1991_timeline.py`.
- **Files** (size, SHA-256):
{files}
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for table in TABLES:
        meta = tl.get(API.format(lang="en", table=table))
        meta_sl = tl.get(API.format(lang="sl", table=table))
        query = {"query": [{"code": v["code"], "selection": {"filter": "all", "values": ["*"]}}
                           for v in json.loads(meta)["variables"]],
                 "response": {"format": "json-stat2"}}
        r = requests.post(API.format(lang="en", table=table), json=query, timeout=300,
                          headers={"User-Agent": tl.USER_AGENT})
        r.raise_for_status()
        json.loads(r.content)                               # fail loudly if the response is not JSON
        for name, content in ((f"{table}.json", r.content), (f"{table}.meta.json", meta),
                              (f"{table}.meta.sl.json", meta_sl)):
            (OUT_DIR / name).write_bytes(content)
            lines.append(tl.file_line(name, content))
        print(table, len(r.content), "bytes")
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(tables="\n".join(f"  - `{t}`: {d}" for t, d in TABLES.items()),
                         date=dt.date.today().isoformat(), files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
