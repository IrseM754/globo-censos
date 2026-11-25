"""Download the ethno-cultural annex of the 2024 Population and Housing Census (RPL 2024) of the National Bureau
of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).

Release page (Romanian only, 20 Oct 2025):
  https://statistica.gov.md/ro/rezultatele-finale-ale-recensamantului-populatiei-si-locuintelor-2024-caracteris-10121_62043.html
Workbook: Anexa_Caracteristici_Etnoculturale_RPL2024.xlsx (41 sheets + "Cuprins"). The sheets used by the map are
5.4 (ethnicity), 5.13 (mother tongue), 5.20 (language usually spoken) and 5.29 (religion), counts by
raion/municipality; see pipeline/transform_bns_moldova_rpl2024.py.

Licence: BNS terms of use, Creative Commons Attribution 4.0 International (CC BY 4.0), so the workbook is versioned.
Saves it as-is to data/raw/moldova/bns_rpl2024/ with a SOURCE.md (SHA-256).

Usage: python download_bns_moldova_rpl2024.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = ("https://statistica.gov.md/ro/rezultatele-finale-ale-recensamantului-populatiei-si-locuintelor-2024-"
        "caracteris-10121_62043.html")
URL = ("https://statistica.gov.md/files/files/ComPresa/Recensamant/2024/Ro/"
       "Anexa_Caracteristici_Etnoculturale_RPL2024.xlsx")
NAME = "Anexa_Caracteristici_Etnoculturale_RPL2024.xlsx"
OUT_DIR = schema.RAW_DIR / "moldova" / "bns_rpl2024"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# BNS Moldova — Population and Housing Census 2024 (RPL 2024): ethno-cultural characteristics

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: {page} (final results of the 2024 census, ethno-cultural characteristics, released 20 Oct 2025;
  Romanian only — there is no English edition of the annex).
- **Reference date**: 2024 census (the sheets of the annex give no exact reference date; the map labels it
  "census 2024"). Usually resident population of the territory covered by the census, without the eastern
  raioane (Left Bank of the Dniester) and Bender municipality (see the footnotes of each sheet).
- **Download date**: {date}
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova".
- **Sheets used** (counts by municipality / raion / ATU Gagauzia, with the CUATM code; rows of the development
  regions Nord, Centru, Sud and UTAG are subtotals and are skipped):
  - **5.4** population by ethnicity ("etnia declarată" + "nu au declarat etnia");
  - **5.13** population by mother tongue;
  - **5.20** population by the language usually spoken;
  - **5.29** population by religion.
  The BNS adds in the language sheets an analytical column that adds up "moldovenească" and "română"; it is not
  used (it would count the same people twice; rule 3).
- **File** (versioned, CC BY 4.0):
  - `{name}` — {url} ({size} bytes, SHA-256 {sha})
- **Transform**: `pipeline/transform_bns_moldova_rpl2024.py` -> `data/processed/moldova_bns_rpl2024.csv`
  (geometry: `data/boundaries/MDRAI2020.*`, geoBoundaries MDA ADM1).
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
