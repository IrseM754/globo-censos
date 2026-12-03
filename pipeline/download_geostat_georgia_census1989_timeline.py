r"""Download the Statistical Yearbook of Georgia 2018 (National Statistics Office of Georgia, Geostat), whose table
2.4 "Population by ethnicity (Population census data)" republishes the ethnic composition at the census of 1989
next to those of 2002 and 2014, for the first position of the timeline (QUESTIONS.md Q125).

Checked on 2026-12-03: Geostat's PxWeb database has no table of a census before 2014, and the five volumes of the
2002 census (data/raw/georgia/geostat_census2002_timeline) give 1989 only for population totals, not for ethnicity,
language or religion. The yearbook table is the only official republication found; it is in thousands of persons.

Text-layer PDF (Georgian in the legacy AcadNusx font encoding, and English), saved as-is to
data/raw/georgia/geostat_census1989_timeline/ with a SOURCE.md (SHA-256). Licence: Geostat terms of use
(https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse citing Geostat as the source, so the
file (~1.4 MB) can be versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_geostat_georgia_census1989_timeline.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

OUT_DIR = schema.RAW_DIR / "georgia" / "geostat_census1989_timeline"
FILES = {"Yearbook_2018.pdf": "https://www.geostat.ge/media/13862/Yearbook_2018.pdf"}

SOURCE_MD = """# Geostat — Statistical Yearbook of Georgia 2018: population by ethnicity at the 1989 census

- **Publisher**: National Statistics Office of Georgia (Geostat).
- **Publication**: Statistical Yearbook of Georgia: 2018 (Tbilisi, 2018; text-layer PDF, Georgian and English).
- **Table used**: 2.4 "Population by ethnicity (Population census data)", thousands of persons and per cent of the
  total population, columns 1989, 2002 and 2014; only 1989 is read. Footnotes of the table: 2) the 2002 and 2014
  columns "do not cover occupied territories of Georgia (Abkhazian Autonomous Republic and Tskhinvali region)"
  (so the 1989 column is the whole republic of that census); 3) the 1989 figure of "Yezidis" "covers Yezidis and
  Kurds".
- **Reference year**: 1989 (population census; the table gives only the year).
- **Download date**: {date}
- **Licence**: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse
  for any purpose citing Geostat as the source.
- **Files**:
{files}
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_geostat_georgia_census1989_timeline.py` (writes nothing until the territory and the unit
  of the figures are decided, see its docstring).
"""


def main() -> int:
    tl.download(OUT_DIR, FILES, SOURCE_MD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
