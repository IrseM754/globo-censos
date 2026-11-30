r"""Download the Scottish Government's "Pupil census supplementary statistics" spreadsheet (pupils in publicly funded
schools in Scotland, by local authority), the newest edition listed on the publication page.

QUESTIONS.md Q83 (user, 2026-11-30): yes to the school censuses as a "pupils only" variant of the UK ethnicity and
language modes. Scotland's pupil census takes place each September; the 2025 edition (census day 10 September
2025) was published with the "Pupil and teacher characteristics 2025" compendium on 9 December 2025 and updated in
March 2026 ("Pupil census supplementary statistics 2025 - March.xlsx", ~1 MB).

Tables used by transform_sg_pupil_census.py: 5.7 (pupils by ethnicity group and local authority, 2012-2025:
White - British, White - Other, Minority ethnic, Not known/not disclosed), 5.2 (pupils by local authority) and 5.8
(main home language: only the count of pupils whose main home language is not English, Gaelic, Scots, Doric or
Sign Language; QUESTIONS.md Q87).

How: plain requests with this pipeline's own User-Agent and ordinary Accept / Accept-Language headers (without an
Accept header www.gov.scot answers an empty "202 Accepted"). After a few requests in a row the site may answer with
an AWS WAF JavaScript challenge instead; the script never tries to get past it: it stops with an error, and the run
is repeated later (or the file is downloaded by hand from the publication page into data/raw/uk/sg_pupil_census/).

Writes:
  data/raw/uk/sg_pupil_census/pupil_census_supplementary_statistics_<year>.xlsx   (as published, OGL v3.0)
  data/raw/uk/sg_pupil_census/SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_sg_pupil_census.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import unquote

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.gov.scot/publications/pupil-census-supplementary-statistics/"
BASE = "https://www.gov.scot"
HEADERS = {"User-Agent": "globo-censos data pipeline", "Accept": "text/html,application/xhtml+xml,*/*",
           "Accept-Language": "en-GB,en"}
LINK = re.compile(r'href="(/binaries/content/documents/govscot/publications/statistics/[^"]*'
                  r'pupil-census-supplementary-statistics-(\d{4})[^"]*\.xlsx)"')
RAW = schema.RAW_DIR / "uk" / "sg_pupil_census"

SOURCE_MD = """# Scottish Government, pupil census: supplementary statistics {year}

- **Publication**: Pupil census supplementary statistics ({page}), edition {year}: "Pupils in Scotland {year}",
  supplementary to the "Pupil and teacher characteristics {year}" compendium. Official statistics (Scottish
  Government, Education Analytical Services).
- **File**: `{original}` ({size} bytes, SHA-256 {sha})
  {url}
- **Download date**: {today}
- **Licence**: Open Government Licence v3.0 (gov.scot content, unless otherwise stated); source: Scottish Government.
- **Reference date**: pupil census day in September {year} (the {year} census took place on 10 September {year}).
- **Coverage**: pupils on the roll of publicly funded schools in Scotland (local authority primary, secondary and
  special schools and grant-aided schools). Independent schools are not included. Local authority rows exclude the
  grant-aided schools, which the "Scotland" row includes (Background Notes). Ethnicity is not collected for pupils of
  grant-aided special schools (counted as "Not known").
- **Symbols** (Background Notes): c = suppressed (1 to 4 pupils, or a value from which another value under 5 could be
  calculated); x = not available; z = not applicable; w = none recorded.
- **Saved as**: `{saved}` (the file as published).
- **Reproduce**: `pipeline/download_sg_pupil_census.py`; transform: `pipeline/transform_sg_pupil_census.py`.
"""


def main() -> int:
    session = requests.Session()
    session.headers.update(HEADERS)
    r = session.get(PAGE, timeout=60)
    r.raise_for_status()
    if not r.text or "awsWafCookieDomainList" in r.text:
        raise RuntimeError(f"{PAGE} answered HTTP {r.status_code} with an empty page or an AWS WAF challenge: "
                           "not bypassed; try again later or download the xlsx by hand")
    links = {int(y): href for href, y in LINK.findall(r.text)}
    if not links:
        raise RuntimeError("no 'pupil-census-supplementary-statistics-<year>' xlsx link on the publication page")
    year = max(links)
    url = BASE + links[year]
    f = session.get(url, timeout=300)
    f.raise_for_status()
    blob = f.content
    if not blob.startswith(b"PK"):
        raise RuntimeError(f"{url} is not an xlsx file ({len(blob)} bytes)")
    RAW.mkdir(parents=True, exist_ok=True)
    saved = RAW / f"pupil_census_supplementary_statistics_{year}.xlsx"
    saved.write_bytes(blob)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, page=PAGE, original=unquote(url.rsplit("/", 1)[-1]).replace("+", " "), size=len(blob),
        sha=hashlib.sha256(blob).hexdigest(), url=url, today=dt.date.today().isoformat(), saved=saved.name),
        encoding="utf-8")
    print(saved, len(blob), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
