"""Download the migration annex of the 2024 Population and Housing Census (RPL 2024) of the National Bureau of
Statistics of the Republic of Moldova (BNS), English edition.

Release page (25 Aug 2025): see PAGE below.
Workbook: Anexa_Caracteristici_Migrationale_RPL2024_en.xlsx (sheets 3.1-3.12). The map uses, for the whole enumerated
territory (the annex has no breakdown by raion for these variables):
  - 3.1  population by place of birth (born in the country, by the parents' place of birth; born in other countries;
         not declared) and by citizenship (Republic of Moldova; Republic of Moldova and another country; another country)
  - 3.5  persons born in other countries by country of birth
  - 3.8  foreign citizens by country of citizenship
See pipeline/transform_bns_moldova_migration.py.

Licence: BNS terms of use, CC BY 4.0, so the workbook is versioned. Saves it as-is with a SOURCE.md (SHA-256).

Usage: .venv\\Scripts\\python.exe pipeline/download_bns_moldova_migration.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = ("https://statistica.gov.md/en/final-results-of-the-2024-population-and-housing-census-migration-"
        "characteristic-10121_61958.html")
URL = ("https://statistica.gov.md/files/files/serii_de_timp/recensamant_2024/date_finale/"
       "Anexa_Caracteristici_Migra%C8%9Bionale_RPL2024_en.xlsx")
NAME = "Anexa_Caracteristici_Migrationale_RPL2024_en.xlsx"
OUT_DIR = schema.RAW_DIR / "moldova" / "bns_rpl2024_migration"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# BNS Moldova — Population and Housing Census 2024 (RPL 2024): migration characteristics (English edition)

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: {page} (final results of the 2024 census, migration characteristics, released 25 Aug 2025).
- **Reference date**: 8 April 2024 (census reference date). Usually resident population of the localities actually
  enumerated: without the administrative-territorial units on the left bank of the Dniester, Bender municipality and
  some localities of Căușeni and Dubăsari districts (footnote 1 of every sheet).
- **Download date**: {date}
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova".
- **Sheets used** (whole enumerated territory; no breakdown by raion for these variables):
  - **3.1** population by place of birth of persons and parents and by citizenship (rows "Total" and "of the
    total, by citizenship");
  - **3.5** persons born in other countries by country of birth (ten countries + "Alte");
  - **3.8** foreign citizens (stateless persons included) by country of citizenship (nine countries + "Other
    countries"), row "Total".
  Country names as printed in the English edition (several in Romanian, e.g. "Ucraina").
- **File** (versioned, CC BY 4.0):
  - `{name}` — {url} ({size} bytes, SHA-256 {sha})
- **Transform**: `pipeline/transform_bns_moldova_migration.py` -> `data/processed/moldova_bns_rpl2024_migration.csv`
  (geometry: `data/boundaries/MDADM2024.*`, the enumerated territory at the country level).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers=HEADERS, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise ValueError(f"{NAME}: not an xlsx workbook")
    (OUT_DIR / NAME).write_bytes(r.content)
    sha = hashlib.sha256(r.content).hexdigest()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, date=dt.date.today().isoformat(), name=NAME, url=URL,
                         size=len(r.content), sha=sha),
        encoding="utf-8")
    print(OUT_DIR / NAME, len(r.content), "bytes", sha)
    return 0


if __name__ == "__main__":
    sys.exit(main())
