"""Download the 2004 Population Census tables of the National Bureau of Statistics of the Republic of Moldova
(Biroul National de Statistica, BNS) used for the map (older year for the timeline, QUESTIONS.md Q84).

Source page: https://statistica.gov.md/ro/caracteristici-demografice-nationale-lingvistice-culturale-52_3669.html
("Recensamantul populatiei 2004" > "Caracteristici demografice, nationale, lingvistice, culturale"; English page
https://statistica.gov.md/en/demographic-national-language-and-cultural-characteristics-52_3670.html links the
same files). Two trilingual (Romanian / Russian / English) Excel workbooks of volume 1:
  7_Populatia_pe_nation_localit_ro.xls   population by nationalities and localities, in territorial aspect
      (counts; 9 nationalities and "others, not stated", for the country, every raion/municipality and locality)
  10_Religia_Rne_ro.xls                  population by religions, in territorial aspect (counts; 12 groups)

Not used (no breakdown by place of residence below the country): table 8 (mother tongue and language usually
spoken by main nationalities, country and urban/rural only), table 11 (citizenship by age, sex and area), and the
migration tables on place of birth (table 1: country only; table 8: raion *of birth*, not of residence).
The BNS PxWeb statbank has no 2004 census folder (2026-12-03: the API lists only current demographic tables).

Licence: BNS terms of use, Creative Commons Attribution 4.0 International (CC BY 4.0), so the workbooks
(~340 KB) are versioned. Saves them as-is to data/raw/moldova/bns_census2004_timeline/ with a SOURCE.md (SHA-256).

Usage: .venv\\Scripts\\python.exe pipeline/download_bns_moldova_census2004_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://statistica.gov.md/ro/caracteristici-demografice-nationale-lingvistice-culturale-52_3669.html"
BASE = "https://statistica.gov.md/files/files/Recensamint/Recensamintul_populatiei/vol_1/"
FILES = ["7_Populatia_pe_nation_localit_ro.xls", "10_Religia_Rne_ro.xls"]
OUT_DIR = schema.RAW_DIR / "moldova" / "bns_census2004_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# BNS Moldova — Population Census 2004: nationality and religion by raion

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: {page} ("Recensamantul populatiei 2004" > "Caracteristici demografice, nationale, lingvistice,
  culturale"; same files linked from the English page
  https://statistica.gov.md/en/demographic-national-language-and-cultural-characteristics-52_3670.html).
- **Reference year**: 2004 (Population Census 2004; the census day is not stated on the results page). Population without the eastern raioane (Left Bank
  of the Dniester) and Bender municipality (footnote "*) Fara raioanele de Est si mun. Bender" of table 7). Table 7
  also lists localities of Causeni raion (Chitcani, Meresenii, Zahorna, Cremenciug, Gisca) and of Dubasari raion
  (Roghi) where the census was not carried out (de facto under Transnistrian jurisdiction); the raion figures
  are those published, without these villages.
- **Download date**: {date}
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova".
- **Tables used**:
  - `7_Populatia_pe_nation_localit_ro.xls` — "Population by nationalities and localities, in territorial aspect":
    counts by raion/municipality (rows "Raionul ...", "Municipiu(l) ...", "UTA Gagauzia"; locality rows are not
    used) for 9 nationalities (moldoveni, ucraineni, rusi, gagauzi, bulgari, romani, evrei, polonezi, tigani)
    and "altele, nedeclarata" (others and not stated, published together).
  - `10_Religia_Rne_ro.xls` — "Population by religions, in territorial aspect": counts by raion/municipality for
    10 religious groups, "fara religie" (without religion) and "nedeclarata" (not stated). The table is split
    over two page blocks (header repeated).
- **Not available by place of residence**: mother tongue and language usually spoken (table 8: country and
  urban/rural only), citizenship (table 11: country and urban/rural only), place of birth (migration tables).
- **Files** (versioned, CC BY 4.0):
{files}
- **Transform**: `pipeline/transform_bns_moldova_census2004_timeline.py` -> `data/processed/moldova_bns_census2004_timeline.csv`
  (geometry: `data/boundaries/MDRAI2020.*`, geoBoundaries MDA ADM1; the 32 raioane, 2 municipalities and ATU
  Gagauzia of the 2004 tables are the units created by the 2003 territorial reform, unchanged since).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        r = requests.get(BASE + name, headers=HEADERS, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"\xd0\xcf\x11\xe0"):
            raise ValueError(f"{name}: not an Excel 97-2003 workbook")
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{name}` — {BASE + name} ({len(r.content)} bytes, SHA-256 {sha})")
        print(OUT_DIR / name, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
