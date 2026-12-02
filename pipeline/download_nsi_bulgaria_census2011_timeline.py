"""Download the Bulgarian 2011 census tables on ethnic group, mother tongue and religion by district (NSI census
results database), for the timeline (QUESTIONS.md Q84).

NSI's database of the 2011 census (censusresults.nsi.bg, "Преброяване 2011 окончателни резултати") renders each
table as an HTML page per district (oblast), chosen with the OBL parameter (BBB = the whole country). This script
saves, as-is, the pages of three tables for the country and the 28 districts:
  R7  "Население по местоживеене, възраст и етническа група"  (ethnic group)
  R8  "Население по местоживеене, възраст и майчин език"      (mother tongue)
  R10 "Население по местоживеене, възраст и вероизповедание"  (religion)

Usage:  .venv\\Scripts\\python.exe pipeline/download_nsi_bulgaria_census2011_timeline.py
Writes data/raw/balgariya/nsi_census2011_timeline/{R7,R8,R10}_<OBL>.html and SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://censusresults.nsi.bg/Census/Reports/2/2/{table}.aspx?OBL={obl}"
TABLES = {"R7": "ethnic group", "R8": "mother tongue", "R10": "religion"}
LICENCE = ("https://www.nsi.bg/en/pages/license-to-use-statistical-information-produced-and-"
           "disseminated-by-the-national-statistical-institute-485")
OUT_DIR = schema.RAW_DIR / "balgariya" / "nsi_census2011_timeline"

SOURCE_MD = """# NSI — Census 2011 final results: population by ethnic group, mother tongue and religion, by district (timeline)

- **Page**: https://censusresults.nsi.bg/Census/ (National Statistical Institute, Bulgaria, "Преброяване 2011
  окончателни резултати" → "Население"), tables R7 (ethnic group), R8 (mother tongue) and R10 (religion), one page
  per district (`OBL` = district code; `BBB` = Bulgaria).
- **URL pattern**: {pattern}
- **Download date**: {date}
- **Licence**: {licence} (re-use with the source cited). Source to cite: National Statistical Institute, Census
  2011.
- **Reference date**: 1 February 2011 (census moment).
- **Layout**: each page holds one HTML table: rows = categories (as published, in Bulgarian), first for the whole
  district ("Общо") then for towns ("В градовете") and villages ("В селата"); columns = total and age groups.
  Footnote: the ethnic group, mother tongue and religion questions were voluntary and the tables distribute only the
  persons who answered them; ".." = confidential data (Statistics Act, art. 25).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_nsi_bulgaria_census2011_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=120, headers={"User-Agent": "globo-censos data pipeline"})
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10)
    raise AssertionError


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    first = get(BASE.format(table="R7", obl="BBB")).decode("utf-8")
    districts = re.findall(r'<option[^>]*value="([A-Z]{3})"', first)
    if len(districts) != 29 or districts[0] != "BBB":
        raise ValueError(f"district list {districts}")
    files = []
    for table in TABLES:
        for obl in districts:
            name = f"{table}_{obl}.html"
            path = OUT_DIR / name
            content = path.read_bytes() if path.is_file() else get(BASE.format(table=table, obl=obl))
            if "Общо" not in content.decode("utf-8"):
                raise ValueError(f"{name}: no table")
            path.write_bytes(content)
            files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
            print(name, len(content), "bytes")
            time.sleep(0.5)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(pattern=BASE.format(table="{R7|R8|R10}", obl="{district}"), date=dt.date.today().isoformat(),
                         licence=LICENCE, files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
