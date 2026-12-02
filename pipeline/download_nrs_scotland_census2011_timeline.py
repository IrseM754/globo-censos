"""Download Scotland's Census 2011 (National Records of Scotland) council-area tables for the timeline (QUESTIONS.md Q84).

The 2011 counterparts of the modes of transform_nrs_scotland.py (Scotland's Census 2022):
  KS201SC  Ethnic group
  QS203SC  Country of birth (detailed)
  KS209SCb Religion (Church of Scotland, Roman Catholic and Other Christian shown separately, as in 2022 UV205)
  KS206SC  Language (its "Language other than English used at home" block; Scotland's 2011 census did not ask
           for a main language)
The 2011 census of Scotland did not ask about passports held (the 2022 UV206 variable), so there is no 2011
counterpart of that mode.

Source: the "Council Area 2011: Bulk data files" ZIP of the NRS census table data page (one CSV per table, headers
and footers removed, areas identified by their S code). The needed members are extracted byte for byte (not
re-encoded) to data/raw/uk/nrs_census2011_timeline/ with a SOURCE.md (SHA-256 of the ZIP and of each member).
Open Government Licence v3.0; ~30 KB -> versioned.

Usage: python download_nrs_scotland_census2011_timeline.py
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

PAGE = "https://www.scotlandscensus.gov.uk/documents/2011-census-table-data-council-area-2011"
ZIP_URL = "https://www.scotlandscensus.gov.uk/media/hjmd0oqr/council-area-blk.zip"
OUT_DIR = schema.RAW_DIR / "uk" / "nrs_census2011_timeline"
HEADERS = {"User-Agent": "census-globe-pipeline"}
MEMBERS = {
    "KS201SC.csv": "KS201SC Ethnic group",
    "QS203SC.csv": "QS203SC Country of birth (detailed)",
    "KS209SCb.csv": "KS209SCb Religion (Church of Scotland, Roman Catholic, Other Christian separately)",
    "KS206SC.csv": "KS206SC Language (proficiency in English, Gaelic, Scots, language other than English used at home)",
}

SOURCE_MD = """# National Records of Scotland — Scotland's Census 2011, council areas: ethnic group, country of birth, religion, language used at home

- **Publisher**: National Records of Scotland (NRS), Scotland's Census 2011, census table data.
- **Page**: {page} ("Council Area 2011: Bulk data files").
- **URL**: {zip_url} (ZIP, {zip_size} bytes, SHA-256 {zip_sha}); the members below are extracted byte for byte.
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/),
  as stated on the NRS page ("All content is available under the Open Government Licence v3.0"). Crown copyright.
  Attribution: "Source: National Records of Scotland, Scotland's Census 2011". Raw files versioned.
- **Reference date**: census day, 27 March 2011 (usual residents; language: usual residents aged 3 and over).
- **Use**: older figures for the timeline (QUESTIONS.md Q84), counterpart of `uk/nrs_census2022`.
- **Layout** (bulk files): a header row of category labels as published (first cell empty), then one row per area:
  `S92000003` (Scotland) and the 32 council areas of 2011 by their 2011 GSS code (`S12...`). Counts use thousands
  separators inside quotes ("5,295,403"); "-" = zero. Category labels are the same as in the standard files of the
  same page (which carry the titles and the footer "In order to protect against disclosure of personal information,
  some records have been swapped between different geographic areas"). 2011 cells are not perturbed: the
  categories of every row add up exactly to the row total.
- **Tables / files**:
{files}
- **Not available in 2011**: passports held (asked only from 2022 in Scotland); main language (the 2011 question
  was "Do you use a language other than English at home?").
- **Transform**: `pipeline/transform_nrs_scotland_census2011_timeline.py` ->
  `data/processed/uk_nrs_census2011_timeline.csv`.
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
