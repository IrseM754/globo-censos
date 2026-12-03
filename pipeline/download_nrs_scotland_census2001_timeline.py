"""Download Scotland's Census 2001 (General Register Office for Scotland, now National Records of Scotland)
council-area tables for the timeline (QUESTIONS.md Q84).

The 2001 counterparts of the 2011 modes of download_nrs_scotland_census2011_timeline.py:
  UV10  Ethnic group (Scotland)     (14 groups)
  UV16  Current religion (Scotland) (Church of Scotland, Roman Catholic and Other Christian separately)
  UV08  Country of birth
Scotland's 2001 census asked about Gaelic only (understanding, speaking, reading, writing), not about a language
used at home or a main language, and not about passports: no 2001 counterpart of those modes.

Source: the "2001 census table data: council area" ZIP of Scotland's Census (one CSV per table, areas by name).
The needed members are extracted byte for byte to data/raw/uk/nrs_census2001_timeline/ with a SOURCE.md
(SHA-256 of the ZIP and of each member). Open Government Licence v3.0; ~20 KB -> versioned.

Usage: python download_nrs_scotland_census2001_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.scotlandscensus.gov.uk/documents/2001-census-table-data-council-area"
ZIP_URL = "https://www.scotlandscensus.gov.uk/media/evyneqox/council-area.zip"
OUT_DIR = schema.RAW_DIR / "uk" / "nrs_census2001_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
MEMBERS = {
    "uv10.csv": "UV10 Ethnic group (Scotland)",
    "uv16.csv": "UV16 Current religion (Scotland)",
    "uv08.csv": "UV08 Country of birth",
}

SOURCE_MD = """# National Records of Scotland — Scotland's Census 2001, council areas: ethnic group, current religion, country of birth

- **Publisher**: General Register Office for Scotland (now National Records of Scotland, NRS), Scotland's Census 2001,
  census table data published on Scotland's Census.
- **Page**: {page} ("2001 census table data: council area", CSV files replicating the census tables).
- **URL**: {zip_url} (ZIP, {zip_size} bytes, SHA-256 {zip_sha}); the members below are extracted byte for byte.
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/),
  as stated on the page ("All content is available under the Open Government Licence v3.0"). Crown copyright.
  Attribution: "Source: National Records of Scotland, Scotland's Census 2001". Raw files versioned.
- **Reference date**: census day, 29 April 2001 (all people = usually resident population).
- **Use**: older figures for the timeline (QUESTIONS.md Q84), counterpart of `uk/nrs_census2011_timeline`.
- **Layout**: title lines, then a header row of category labels as published (first cell empty, first label
  "ALL PEOPLE"), then one row for "SCOTLAND" and one per 2001 council area, identified by name only (e.g.
  "Argyll & Bute", "Edinburgh, City of", "Eilean Siar"). "-" = zero. Encoding: Latin-1.
- **Tables / files**:
{files}
- **Not available in 2001**: language used at home or main language (only Gaelic ability was asked); passports.
- **Transform**: `pipeline/transform_nrs_scotland_census2001_timeline.py` ->
  `data/processed/uk_nrs_census2001_timeline.csv`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.get(ZIP_URL, headers=HEADERS, timeout=600)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise ValueError(f"{ZIP_URL}: not a ZIP file")
    z = zipfile.ZipFile(io.BytesIO(r.content))
    files = []
    for name, title in MEMBERS.items():
        data = z.read(name)
        (OUT_DIR / name).write_bytes(data)
        files.append(f"  - `{name}`: {title} ({len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()})")
        print(OUT_DIR / name, len(data), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        page=PAGE, zip_url=ZIP_URL, zip_size=len(r.content), zip_sha=hashlib.sha256(r.content).hexdigest(),
        date=dt.date.today().isoformat(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
