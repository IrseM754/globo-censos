"""Download Northern Ireland Census 2021 main statistics tables (NISRA) for QUESTIONS.md Q25 = A.

Tables (Excel workbooks with sheets Settlement / Ward / LGD / NI; only LGD and NI are used):
  MS-B01 Ethnic group
  MS-B19 Religion
  MS-B12 Main language
  MS-A16 Country of birth - basic detail
  MS-A20 Passports held (person based) - basic detail (classification 1)

Saves, as-is, to data/raw/uk/nisra_census2021/ with a SOURCE.md (SHA-256). Open Government Licence v3.0
(NISRA crown copyright page); ~1.7 MB -> versioned.

Usage: python download_nisra_ni.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.nisra.gov.uk/system/files/statistics"
OUT_DIR = schema.RAW_DIR / "uk" / "nisra_census2021"
HEADERS = {"User-Agent": "census-globe-pipeline"}
TABLES = {
    "ms-b01": ("MS-B01 Ethnic group", "census-2021-main-statistics-ethnicity-tables"),
    "ms-b19": ("MS-B19 Religion", "census-2021-main-statistics-religion-tables"),
    "ms-b12": ("MS-B12 Main language", "census-2021-main-statistics-language-tables"),
    "ms-a16": ("MS-A16 Country of birth - basic detail", "census-2021-main-statistics-demography-tables-country-birth"),
    "ms-a20": ("MS-A20 Passports held (person based) - basic detail (classification 1)",
               "census-2021-main-statistics-demography-tables-passports-held"),
}

SOURCE_MD = """# NISRA — Census 2021 (Northern Ireland) main statistics: ethnic group, religion, main language, country of birth, passports held

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), Census 2021 main statistics
  (https://www.nisra.gov.uk/statistics/2021-census/results/main-statistics).
- **Tables** (publication page -> file):
{tables}
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (https://www.nisra.gov.uk/crown-copyright,
  https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Attribution: "Source: NISRA, Census 2021".
- **Reference year**: 2021 (census day 21 March 2021; usual residents; main language: usual residents aged 3+).
- **Layout**: each workbook has sheets Cover_sheet, Settlement, Ward, LGD, NI, Notes; table "a" (counts) starts at
  the row whose first cell is "Geography" (columns Geography, Geography code, total, categories), followed by
  table "b" (percentages, not used). LGD = the 11 Local Government Districts 2014 (N09 codes), NI = N92000002.
  Column labels carry "[note n]" markers and line breaks (removed by the transform). NISRA applies statistical
  disclosure control, so the Northern Ireland total differs by a few persons between tables.
- **Files** (versioned, ~1.7 MB):
{files}
- **Transform**: `pipeline/transform_nisra_ni.py` -> `data/processed/uk_nisra_census2021.parquet`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tables, files = [], []
    for name, (title, page) in TABLES.items():
        url = f"{BASE}/census-2021-{name}.xlsx"
        r = requests.get(url, headers=HEADERS, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{url}: not an xlsx file")
        path = OUT_DIR / f"census-2021-{name}.xlsx"
        path.write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        tables.append(f"  - {title}: https://www.nisra.gov.uk/publications/{page} -> {url}")
        files.append(f"  - `{path.name}` ({len(r.content)} bytes, SHA-256 {sha})")
        print(path, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(tables="\n".join(tables), files="\n".join(files), date=dt.date.today().isoformat()),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
