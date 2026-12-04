"""Download the 2014 Population and Housing Census tables of the National Bureau of Statistics of the Republic
of Moldova (Biroul National de Statistica, BNS) used for the map.

Source page: https://statistica.gov.md/en/census-of-population-and-housing-2014-122.html ("Results"), two
trilingual (Romanian / Russian / English) Excel workbooks:
  Caracteristici_populatie_RPL_2014_rom_rus_eng.xls         sheets 12, 13, 14: ethnicity, mother tongue and
      language usually used for communication by raion/municipality (population that declared it and the
      structure in % of it, stored at full precision)
  Caracteristici_populatie_Comune_RPL_2014_rom_rus_eng.xls  sheet 2.1: population by religion by
      raion/municipality (counts: total enumerated population, 14 religious groups, did not declare)

The BNS PxWeb census folder (RPL) is no longer reachable through the PxWeb API (2026-11-23: "Parameter error";
a search for census tables only finds the population by age), so the published workbooks are used.

Licence: BNS terms of use, Creative Commons Attribution 4.0 International (CC BY 4.0), so the workbooks
(~430 KB) are versioned. Saves them as-is to data/raw/moldova/bns_census2014_timeline/ with a SOURCE.md (SHA-256).

Usage: python download_bns_moldova_census2014_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://statistica.gov.md/en/census-of-population-and-housing-2014-122.html"
BASE = "https://statistica.gov.md/files/files/Recensamint/Recensamint_pop_2014/Rezultate/Tabele/"
FILES = ["Caracteristici_populatie_RPL_2014_rom_rus_eng.xls",
         "Caracteristici_populatie_Comune_RPL_2014_rom_rus_eng.xls"]
OUT_DIR = schema.RAW_DIR / "moldova" / "bns_census2014_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# BNS Moldova — Population and Housing Census 2014: ethnicity, languages and religion by raion

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: {page} ("Results" of the 2014 census).
- **Reference date**: 12 May 2014 (census day). Enumerated population, without the eastern raioane (Left Bank
  of the Dniester) and Bender municipality, which the census did not cover (BNS footnote to table 1).
- **Download date**: {date}
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova"; the map shows derived counts (see
  below), which is stated as a modification.
- **Tables used**:
  - `Caracteristici_populatie_RPL_2014_rom_rus_eng.xls`, sheets **12** (ethnic structure), **13** (mother tongue)
    and **14** (language usually used for communication), "in territorial aspect": per raion/municipality the
    population that declared the item and its structure **in %** (8 published groups: the 7 largest and
    "other"). The percentages are stored in the workbook at full double precision, so
    `% x declared / 100` gives back the exact whole counts (every value is within 1e-9 of an integer and the
    counts add up exactly to the declared population; checked by the transform, which fails otherwise). A dash
    ("-") is a zero cell. The population that did not declare the item is the enumerated total of sheet 2.1
    minus the declared population of the sheet (both published counts).
  - `Caracteristici_populatie_Comune_RPL_2014_rom_rus_eng.xls`, sheet **2.1** (population by religion, in
    territorial aspect): counts of the enumerated population, 14 religious groups and the population that did
    not declare a religion, for the 35 units (Chisinau, Balti, 32 raioane, ATU Gagauzia).
  - same workbook, sheet **3** (persons by citizenship, age group, sex and areas), whole country only: citizens
    of Moldova, citizens of other countries, without citizenship (all ages, total population).
- **Files** (versioned, CC BY 4.0):
{files}
- **Transform**: `pipeline/transform_bns_moldova_census2014_timeline.py` -> `data/processed/moldova_bns_census2014_timeline.csv`
  (geometry: `data/boundaries/MDRAI2020.*`, geoBoundaries MDA ADM1).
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
