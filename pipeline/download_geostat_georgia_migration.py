"""Download the international-migration tables of the 2024 General Population Census of the National Statistics
Office of Georgia (Geostat): population by country of birth and population by country of citizenship.

Release page: https://www.geostat.ge/en/modules/categories/914/international-migration ("2024 Population Census of
Georgia results", "Download Data - XLS"; Georgian edition: PAGE_KA). Both tables are published for the whole of
Georgia only (rows = categories, columns = 5-year age groups by sex; no breakdown by region of residence), so the
map draws them on one polygon at the country level (GEADM2024; pipeline/transform_boundaries_georgia_regions.py).
  - table 1 — population of Georgia by country of birth, 5-year age groups and sex (media 80642 en / 80641 ka)
  - table 2 — population of Georgia by country of citizenship, 5-year age groups and sex (media 80646 en / 80643 ka)
See pipeline/transform_geostat_georgia_migration.py.

Licence: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for any
purpose citing Geostat as the source, so the workbooks are versioned (as the other 2024 census tables). Saved as-is
to data/raw/georgia/geostat_census2024_migration/ with a SOURCE.md (SHA-256 recorded).

Usage: .venv\\Scripts\\python.exe pipeline/download_geostat_georgia_migration.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.geostat.ge/en/modules/categories/914/international-migration"
PAGE_KA = "https://www.geostat.ge/ka/modules/categories/914/gare-migratsia"
# English (en) and Georgian (ka) editions of the same two tables; the Georgian file names are the percent-encoded
# titles linked from the Georgian page.
FILES = {
    "1_country_of_birth.en.xlsx":
        "https://geostat.ge/media/80642/1.-Population-by-country-of-birth%2C-5-year-age-groups-and-sex.xlsx",
    "2_country_of_citizenship.en.xlsx":
        "https://geostat.ge/media/80646/2.-Population-by-country-of-citizenship%2C-5-year-age-groups-and-sex.xlsx",
    "1_country_of_birth.ka.xlsx": "https://geostat.ge/media/80641/1.-%E1%83%9B%E1%83%9D%E1%83%A1%E1%83%90%E1%83%AE%E1%83%9A%E1%83%94%E1%83%9D%E1%83%91%E1%83%90-%E1%83%93%E1%83%90%E1%83%91%E1%83%90%E1%83%93%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%A5%E1%83%95%E1%83%94%E1%83%A7%E1%83%9C%E1%83%98%E1%83%A1%2C-5-%E1%83%AC%E1%83%9A%E1%83%98%E1%83%90%E1%83%9C%E1%83%98-%E1%83%90%E1%83%A1%E1%83%90%E1%83%99%E1%83%9D%E1%83%91%E1%83%A0%E1%83%98%E1%83%95%E1%83%98-%E1%83%AF%E1%83%92%E1%83%A3%E1%83%A4%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%93%E1%83%90-%E1%83%A1%E1%83%A5%E1%83%94%E1%83%A1%E1%83%98%E1%83%A1-%E1%83%9B%E1%83%98%E1%83%AE%E1%83%94%E1%83%93%E1%83%95%E1%83%98%E1%83%97.xlsx",
    "2_country_of_citizenship.ka.xlsx": "https://geostat.ge/media/80643/2.-%E1%83%9B%E1%83%9D%E1%83%A1%E1%83%90%E1%83%AE%E1%83%9A%E1%83%94%E1%83%9D%E1%83%91%E1%83%90-%E1%83%9B%E1%83%9D%E1%83%A5%E1%83%90%E1%83%9A%E1%83%90%E1%83%A5%E1%83%94%E1%83%9D%E1%83%91%E1%83%98%E1%83%A1-%E1%83%A5%E1%83%95%E1%83%94%E1%83%A7%E1%83%9C%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%93%E1%83%90-5-%E1%83%AC%E1%83%9A%E1%83%98%E1%83%90%E1%83%9C%E1%83%98-%E1%83%90%E1%83%A1%E1%83%90%E1%83%99%E1%83%9D%E1%83%91%E1%83%A0%E1%83%98%E1%83%95%E1%83%98-%E1%83%AF%E1%83%92%E1%83%A3%E1%83%A4%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%9B%E1%83%98%E1%83%AE%E1%83%94%E1%83%93%E1%83%95%E1%83%98%E1%83%97.xlsx",
}
OUT_DIR = schema.RAW_DIR / "georgia" / "geostat_census2024_migration"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# Geostat — 2024 General Population Census of Georgia: country of birth and country of citizenship

- **Publisher**: National Statistics Office of Georgia (Geostat).
- **Page**: {page} ("2024 Population Census of Georgia results", international migration; Georgian edition:
  {page_ka}).
- **Reference date**: 14 November 2024 (census moment, "as of November 14, 2024" in every table). The census did not
  cover the occupied territories (Abkhazia and the Tskhinvali region / South Ossetia): "Does not include occupied
  territories of Georgia".
- **Download date**: {date}
- **Licence**: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for
  any purpose, citing "Source: National Statistics Office of Georgia (Geostat)".
- **Tables** (English `.en` and Georgian `.ka` editions; **whole of Georgia only**, rows = categories, columns =
  total and 5-year age groups, by sex; the map uses the "Both sexes" block, column "Total"):
  - table 1 — population of Georgia by country of birth (Georgia; foreign countries, of which ten countries and
    "Other"; not stated);
  - table 2 — population of Georgia by country of citizenship (Georgia; foreign countries, of which ten countries
    and "Other"; dual citizenship; stateless; not stated).
- **Files** (versioned):
{files}
- **Transform**: `pipeline/transform_geostat_georgia_migration.py` -> `data/processed/georgia_geostat_census2024_migration.csv`
  (geometry: `data/boundaries/GEADM2024.*`, the enumerated territory at the country level).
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
        SOURCE_MD.format(page=PAGE, page_ka=PAGE_KA, date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
