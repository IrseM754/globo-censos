"""Download the 2024 General Population Census tables of the National Statistics Office of Georgia (Geostat) used for
the map: population by regions and self-governed units (municipalities) by nationality (ethnicity), native language
and religion.

Release page: https://www.geostat.ge/en/modules/categories/910/demographic-and-social-characteristics
("2024 Population Census of Georgia results", "Download Data - XLS"). The census results site
(https://census2024.geostat.ge/en) links back to these category pages; the Geostat PxWeb has no 2024 census folder
(2026-11-25: only "Population Census 2014").

Licence: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for any
purpose citing Geostat as the source, so the workbooks are versioned (as the 2014 census extracts). Saved as-is to
data/raw/georgia/geostat_census2024/ with a SOURCE.md (SHA-256 recorded).

Usage: python download_geostat_georgia_census2024.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.geostat.ge/en/modules/categories/910/demographic-and-social-characteristics"
KA_PAGE = "https://www.geostat.ge/ka/modules/categories/910/demografiuli-da-sotsialuri-makhasiateblebi"
# English (en) and Georgian (ka) editions of the same three tables; the Georgian file names are long
# percent-encoded titles, stored here as published on the Georgian page.
FILES = {
    "4_nationality.en.xlsx":
        "https://geostat.ge/media/80623/4.-Population-by-regions%2C-self-governed-units%2C-sex-and-nationality.xlsx",
    "5_native_language.en.xlsx":
        "https://geostat.ge/media/80624/5.-Population-by-regions%2C-self-governed-units%2C-native-language-and-"
        "Georgian-language-knowledge-level.xlsx",
    "6_religion.en.xlsx":
        "https://geostat.ge/media/80625/6.-Population-by-regions%2C-self-governed-units%2C-sex-and-religion.xlsx",
    "4_nationality.ka.xlsx": "https://geostat.ge/media/80629/4.-%E1%83%9B%E1%83%9D%E1%83%A1%E1%83%90%E1%83%AE%E1%83%9A%E1%83%94%E1%83%9D%E1%83%91%E1%83%90-%E1%83%A0%E1%83%94%E1%83%92%E1%83%98%E1%83%9D%E1%83%9C%E1%83%94%E1%83%91%E1%83%98%E1%83%A1%2C-%E1%83%97%E1%83%95%E1%83%98%E1%83%97%E1%83%9B%E1%83%9B%E1%83%90%E1%83%A0%E1%83%97%E1%83%95%E1%83%94%E1%83%9A%E1%83%98-%E1%83%94%E1%83%A0%E1%83%97%E1%83%94%E1%83%A3%E1%83%9A%E1%83%94%E1%83%91%E1%83%98%E1%83%A1%2C-%E1%83%A1%E1%83%A5%E1%83%94%E1%83%A1%E1%83%98-%E1%83%93%E1%83%90-%E1%83%94%E1%83%A0%E1%83%9D%E1%83%95%E1%83%9C%E1%83%94%E1%83%91%E1%83%98%E1%83%A1--%E1%83%9B%E1%83%98%E1%83%AE%E1%83%94%E1%83%93%E1%83%95%E1%83%98%E1%83%97.xlsx",
    "5_native_language.ka.xlsx": "https://geostat.ge/media/80630/5.-%E1%83%9B%E1%83%9D%E1%83%A1%E1%83%90%E1%83%AE%E1%83%9A%E1%83%94%E1%83%9D%E1%83%91%E1%83%90-%E1%83%97%E1%83%95%E1%83%98%E1%83%97%E1%83%9B%E1%83%9B%E1%83%90%E1%83%A0%E1%83%97%E1%83%95%E1%83%94%E1%83%9A%E1%83%98-%E1%83%94%E1%83%A0%E1%83%97%E1%83%94%E1%83%A3%E1%83%9A%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%93%E1%83%90-%E1%83%9B%E1%83%A8%E1%83%9D%E1%83%91%E1%83%9A%E1%83%98%E1%83%A3%E1%83%A0%E1%83%98-%E1%83%94%E1%83%9C%E1%83%98%E1%83%A1-%E1%83%9B%E1%83%98%E1%83%AE%E1%83%94%E1%83%93%E1%83%95%E1%83%98%E1%83%97.xlsx",
    "6_religion.ka.xlsx": "https://geostat.ge/media/80631/6.--%E1%83%9B%E1%83%9D%E1%83%A1%E1%83%90%E1%83%AE%E1%83%9A%E1%83%94%E1%83%9D%E1%83%91%E1%83%90-%E1%83%97%E1%83%95%E1%83%98%E1%83%97%E1%83%9B%E1%83%9B%E1%83%90%E1%83%A0%E1%83%97%E1%83%95%E1%83%94%E1%83%9A%E1%83%98-%E1%83%94%E1%83%A0%E1%83%97%E1%83%94%E1%83%A3%E1%83%9A%E1%83%94%E1%83%91%E1%83%98%E1%83%A1%2C-%E1%83%A1%E1%83%A5%E1%83%94%E1%83%A1%E1%83%98%E1%83%A1-%E1%83%93%E1%83%90-%E1%83%90%E1%83%A6%E1%83%9B%E1%83%A1%E1%83%90%E1%83%A0%E1%83%94%E1%83%91%E1%83%9A%E1%83%9D%E1%83%91%E1%83%98%E1%83%A1-%E1%83%9B%E1%83%98%E1%83%AE%E1%83%94%E1%83%93%E1%83%95%E1%83%98%E1%83%97.xlsx",
}
OUT_DIR = schema.RAW_DIR / "georgia" / "geostat_census2024"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# Geostat — 2024 General Population Census of Georgia: nationality, native language and religion

- **Publisher**: National Statistics Office of Georgia (Geostat).
- **Page**: {page} ("2024 Population Census of Georgia results", demographic and social characteristics;
  Georgian edition: {ka_page}).
- **Reference date**: 2024 General Population Census (see the notes of each workbook). The census did not cover
  the occupied territories (Abkhazia and the Tskhinvali region / South Ossetia).
- **Download date**: {date}
- **Licence**: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for
  any purpose, citing "Source: National Statistics Office of Georgia (Geostat)".
- **Tables** (English `.en` and Georgian `.ka` editions; by region, Tbilisi, the Autonomous Republic of Adjara and self-governed units):
  - table 4 — population by regions, self-governed units, sex and nationality;
  - table 5 — population by regions, self-governed units, native language and Georgian language knowledge level;
  - table 6 — population by regions, self-governed units, sex and religion.
- **Files** (versioned):
{files}
- **Transform**: `pipeline/transform_geostat_georgia_census2024.py` -> `data/processed/georgia_geostat_census2024.csv`
  (geometry: `data/boundaries/GEADM2019.*`).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, url in FILES.items():
        r = requests.get(url, headers=HEADERS, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{name}: not an xlsx workbook")
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{name}` — {url} ({len(r.content)} bytes, SHA-256 {sha})")
        print(OUT_DIR / name, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, ka_page=KA_PAGE, date=dt.date.today().isoformat(), files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
