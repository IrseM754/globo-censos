"""Download Census 2021 (England and Wales) topic summaries on ethnicity, religion, language, country of birth
and passports held from the Nomis API (ONS).

Saves, as-is, one CSV per table and geography type to data/raw/uk/ons_census2021_ew/ with a SOURCE.md:
  TS021 ethnic group (20 categories)      NM_2041_1
  TS030 religion (10)                     NM_2049_1
  TS024 main language (detailed)          NM_2043_1
  TS004 country of birth                  NM_2024_1
  TS005 passports held                    NM_2025_1
at TYPE424 (local authorities: district / unitary as of April 2023), TYPE480 (regions) and TYPE499
(countries). OGL v3.0; ~18 MB of verbose CSV → not versioned (.gitignore), SHA-256 in SOURCE.md.

The transform waits for the geometry decision (QUESTIONS.md Q25): there are no UK boundaries in the
catalogues yet (the UK is no longer in NUTS 2024 / LAU 2024).

Usage: python download_nomis_ew.py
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

API = "https://www.nomisweb.co.uk/api/v01/dataset"
TABLES = {"TS021": ("NM_2041_1", "Ethnic group"),
          "TS030": ("NM_2049_1", "Religion"),
          "TS024": ("NM_2043_1", "Main language (detailed)"),
          "TS004": ("NM_2024_1", "Country of birth"),
          "TS005": ("NM_2025_1", "Passports held")}
GEOGRAPHIES = {"TYPE424": "local authorities: district / unitary (as of April 2023)",
               "TYPE480": "regions",
               "TYPE499": "countries"}
OUT_DIR = schema.RAW_DIR / "uk" / "ons_census2021_ew"
HEADERS = {"User-Agent": "census-globe-pipeline"}
PAGE = 25000

SOURCE_MD = """# ONS — Census 2021 (England and Wales) topic summaries: ethnic group, religion, main language, country of birth, passports held (via Nomis)

- **Page**: https://www.nomisweb.co.uk/sources/census_2021_ts (Census 2021 topic summaries, Office for National
  Statistics, served by Nomis); API documentation https://www.nomisweb.co.uk/api/v01/help
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/);
  Nomis marks every value "F — Free (free for publication)". Source to cite: Office for National Statistics,
  Census 2021, via Nomis. Raw files **not versioned** (~18 MB of verbose CSV); regenerate with the script.
- **Reference year**: 2021 (census day 21 March 2021; usual residents).
- **Layout**: Nomis CSV, one row per geography × category; `GEOGRAPHY_CODE` = ONS GSS code (E06/E07/E08/E09/W06
  local authorities as of April 2023; E12 regions; K04000001 England and Wales, E92000001 England, W92000004
  Wales); category columns `C2021_*_NAME` (first category = "Total: All usual residents"), `OBS_VALUE` = count.
  ONS applies cell key perturbation, so categories may not add up exactly to the total.
- **Files**:
{files}
- Transform: pending the UK geometry decision (QUESTIONS.md Q25).
"""


def fetch_all(url: str) -> bytes:
    """Nomis returns at most 25 000 rows per call: page with `recordoffset` and join the pages (one header).
    Checks the row count against the RECORD_COUNT column."""
    pages, offset = [], 0
    while True:
        r = requests.get(f"{url}&recordoffset={offset}", headers=HEADERS, timeout=600)
        r.raise_for_status()
        if not r.content.startswith(b'"DATE"'):
            raise ValueError(f"{url}: not a Nomis CSV")
        lines = r.content.splitlines(keepends=True)
        pages.append(lines if not pages else lines[1:])
        rows = sum(len(p) for p in pages) - 1
        time.sleep(1)
        if len(lines) - 1 < PAGE:
            break
        offset += PAGE
    header = pages[0][0].decode().strip().split(",")
    last = pages[-1][-1].decode().strip().split(",") if rows else []
    if rows and int(last[header.index('"RECORD_COUNT"')]) != rows:
        raise ValueError(f"{url}: {rows} rows, RECORD_COUNT {last[header.index(chr(34) + 'RECORD_COUNT' + chr(34))]}")
    return b"".join(line for p in pages for line in p)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls, files = [], []
    for table, (ds, title) in TABLES.items():
        for geo in GEOGRAPHIES:
            url = f"{API}/{ds}.data.csv?date=latest&geography={geo}&measures=20100"
            content = fetch_all(url)
            name = f"{table}_{geo}.csv"
            (OUT_DIR / name).write_bytes(content)
            sha = hashlib.sha256(content).hexdigest()
            urls.append(f"  - {table} {title}, {GEOGRAPHIES[geo]}: {url} (pages of {PAGE} rows, `&recordoffset=`)")
            files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {sha})")
            print(name, len(content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(urls="\n".join(urls), date=dt.date.today().isoformat(), files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
