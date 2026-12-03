r"""Download the chapter "Population" of the Statistical Yearbook of the Republic of Moldova 2017 (National Bureau
of Statistics, BNS), whose table 2.1.8 republishes the population by main nationalities at the censuses of 1959,
1970, 1979, 1989, 2004 and 2014, for the first position of the timeline (QUESTIONS.md Q125).

The 2017 edition is the last one with that table (the chapters of the 2018-2023 and 2025 editions were checked on
2026-12-03: none has a table by nationality, language or religion with a census before 2004). The BNS pages of the
2004 census have no 1989 table by nationality, mother tongue or religion either (their table 1 only gives the
population by sex and area at the censuses of 1959-2004).

Text-layer PDF (trilingual: Romanian / Russian / English), saved as-is to data/raw/moldova/bns_census1989_timeline/
with a SOURCE.md (SHA-256). Licence: BNS terms of use, Creative Commons Attribution 4.0 International (CC BY 4.0),
as for the other BNS sources of the project, so the file (~0.7 MB) can be versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_bns_moldova_census1989_timeline.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

OUT_DIR = schema.RAW_DIR / "moldova" / "bns_census1989_timeline"
FILES = {"2_AS_2017.pdf": "https://statistica.gov.md/public/files/publicatii_electronice/Anuar_Statistic/2017/2_AS.pdf"}

SOURCE_MD = """# BNS Moldova — Statistical Yearbook 2017, chapter 2 "Population": nationalities at the 1989 census

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul Național de Statistică, BNS).
- **Publication**: Anuarul Statistic al Moldovei 2017 / Statistical Yearbook of Moldova 2017, chapter 2
  "Populație / Население / Population" (text-layer PDF, trilingual).
- **Table used**: 2.1.8 "Populația pe principalele naționalități (conform datelor recensămintelor populaţiei) /
  Population by main nationalities (according to Population Censuses data)", persons, column 1989. Footnote 1 of
  the table (columns 1959-1989): "Data are presented in total for the country"; footnote 2 (2014): "Enumerated
  persons". The chapter's notes give the date of the 1989 census as 12 January.
- **Reference year**: 1989 (population census of 12 January 1989, whole republic).
- **Download date**: {date}
- **Licence**: BNS terms of use, Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html). Cite: National
  Bureau of Statistics of the Republic of Moldova, Statistical Yearbook 2017.
- **Files**:
{files}
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_bns_moldova_census1989_timeline.py`.
"""


def main() -> int:
    tl.download(OUT_DIR, FILES, SOURCE_MD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
