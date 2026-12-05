r"""Download the report of the Census of Gibraltar 2001 (HM Government of Gibraltar, Statistics Office) as published,
for the first step of the timeline (QUESTIONS.md Q125: Gibraltar near 2000; the census before it is 1991).

The report (PDF with a text layer, ~0.8 MB) is listed on the Statistics Office's census page
(https://www.gibraltar.gov.gi/statistics/census/census-reports). Its tables 3 ("Population by Place of Birth,
Nationality and Sex") and 4 a-c ("Population by Religion and Nationality") give the usually-resident population of
the whole territory by place of birth, nationality group and religion. No spreadsheet of the 2001 census exists.

Licence: site-wide Crown Copyright notice of gibraltar.gov.gi ("Reproduction is authorised, provided that the
material is used accurately", https://www.gibraltar.gov.gi/copyright-and-disclaimer), as for the 2022 report. The PDF
is small and versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_gibraltar_census2001_timeline.py
Writes data/raw/gibraltar/census2001_timeline/{census_of_gibraltar_2001.pdf, SOURCE.md}.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

URL = "https://www.gibraltar.gov.gi/new/sites/default/files/HMGoG_Documents/census_of_gibraltar_2001.pdf"
PAGE = "https://www.gibraltar.gov.gi/statistics/census/census-reports"
OUT_DIR = schema.RAW_DIR / "gibraltar" / "census2001_timeline"
PDF = OUT_DIR / "census_of_gibraltar_2001.pdf"
HEADERS = {"User-Agent": "Mozilla/5.0 (data pipeline)"}

SOURCE_MD = """# HM Government of Gibraltar — Census of Gibraltar 2001, report (timeline)

- **Publisher**: HM Government of Gibraltar, Statistics Office (final results published March 2003).
- **URL**: {url} (linked from {page})
- **Reference date**: census night of Monday 12 November 2001; usually-resident population (27,495 persons; British
  servicemen, their families, visitors and transients excluded, report Table A).
- **Download date**: {date}
- **Licence**: Crown Copyright; site notice (https://www.gibraltar.gov.gi/copyright-and-disclaimer): "Reproduction is
  authorised, provided that the material is used accurately". PDF versioned.
- **File**: `{name}` ({size} bytes, SHA-256 {sha})
- **Content used** (Gibraltar drawn as one unit, QUESTIONS.md Q43 = A), read by
  `pipeline/transform_gibraltar_census2001_timeline.py`: Table 3 "Population by Place of Birth, Nationality and Sex"
  (place of birth: Gibraltar, U.K., Morocco, Spain, Other EU, Other) and Tables 4 a-c "Male / Female / Total
  Population by Religion and Nationality" (religion, and the nationality groups Gibraltarian, Other British,
  Moroccan, Spanish, Other EU, Other from the TOTAL row). Year of reference 2001.
- **Caveat printed in the report**: the number of Moroccans fell 47 % since 1991, partly because of difficulties in
  enumerating the Moroccan community (Ramadan close to the census date), mainly because fewer Moroccans lived and
  worked in Gibraltar.
- **Use**: first step of the timeline (QUESTIONS.md Q125).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers=HEADERS, timeout=600)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF"):
        raise ValueError("not a PDF")
    PDF.write_bytes(r.content)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        url=URL, page=PAGE, date=dt.date.today().isoformat(), name=PDF.name, size=len(r.content),
        sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    print(PDF, len(r.content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
