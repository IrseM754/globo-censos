"""Download the national place-of-birth tables of the Hungarian 2011 census publication "Demográfiai adatok"
(KSH), for the timeline (QUESTIONS.md Q84, Q125).

  1.1.9   "A népesség száma és megoszlása születési hely és nemek szerint": retrospective table (censuses of
          1930, 1949, 2001 and 2011): born in Hungary / born abroad (/ unknown place)
  2.1.18  "A népesség állampolgárság, születési ország és nemek szerint, 2011": country of birth (7 neighbouring
          countries, other European country, the other continents, unknown) by citizenship group
Both are published for the whole country only (the regional tables give "same settlement / other settlement /
abroad", not the country).

Usage:  .venv\\Scripts\\python.exe pipeline/download_ksh_hungary_birthplace_timeline.py
Writes data/raw/magyarorszag/ksh_census2011_birthplace_timeline/{page.html, the two .xls, SOURCE.md}.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

PAGE = "https://www.ksh.hu/nepszamlalas/tablak_demografia"
BASE = "https://www.ksh.hu/nepszamlalas/docs/tablak/demografia/"
FILES = {"page.html": PAGE, "04_01_01_09.xls": BASE + "04_01_01_09.xls", "04_02_01_18.xls": BASE + "04_02_01_18.xls"}
OUT_DIR = schema.RAW_DIR / "magyarorszag" / "ksh_census2011_birthplace_timeline"

SOURCE_MD = """# KSH — Population Census 2011, demographic data: population by place and country of birth, 2001 and 2011 (timeline)

- **Publisher**: Központi Statisztikai Hivatal (KSH, Hungarian Central Statistical Office).
- **Page**: https://www.ksh.hu/nepszamlalas/tablak_demografia ("2011. évi népszámlálás — Demográfiai adatok";
  saved as `page.html`, ISO-8859-2).
- **Tables**:
  - 1.1.9 "A népesség száma és megoszlása születési hely és nemek szerint" (population by place of birth and
    sex; blocks 1930, 1949, 2001, 2011: born in Hungary, born abroad, born at an unknown place, total). The block
    2001 is used (column "Összesen", number).
  - 2.1.18 "A népesség állampolgárság, születési ország és nemek szerint, 2011" (population by citizenship,
    country of birth and sex, 2011). The block "Összesen" (both sexes), column "Összesen" (all citizenships) is
    used.
- **Download date**: {date}
- **Licence**: https://www.ksh.hu/copyright_eng (HCSO terms of use: content of ksh.hu, including tables, is
  published under Creative Commons Attribution 4.0 International, CC BY 4.0; source to cite: "Source: HCSO /
  ksh.hu"). Small files, versioned.
- **Reference dates**: 1 February 2001 and 1 October 2011 (census days). "–" = zero.
- **Use**: country of birth of Hungary in 2001 and 2011 for the timeline (QUESTIONS.md Q84); whole country only.
  Transform: `pipeline/transform_ksh_hungary_birthplace_timeline.py`.
- **Files** (size, SHA-256, URL):
{files}
"""


def main() -> int:
    tl.download(OUT_DIR, FILES, SOURCE_MD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
