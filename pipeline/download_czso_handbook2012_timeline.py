"""Download table 1-17 of the ČSÚ Demographic Handbook 2012 (population by ethnicity and mother tongue at the
censuses of 1970, 1991, 2001 and 2011), for the timeline (QUESTIONS.md Q84, Q125).

The census sources already used for 2001 (tables by okres and kraj) and 2011 (open data, a selection of indicators)
do not carry the mother tongue; this handbook table republishes the national cross-tabulation of each census.

Usage:  .venv\\Scripts\\python.exe pipeline/download_czso_handbook2012_timeline.py
Writes data/raw/cesko/czso_handbook2012_timeline/{page.html, 4032130117.xls, SOURCE.md}.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

PAGE = "https://csu.gov.cz/produkty/demograficka-prirucka-2012-xwafiyp4ne"
FILES = {
    "page.html": PAGE,
    "4032130117.xls": "https://csu.gov.cz/docs/107508/e60906f6-0c6e-aa36-dc90-dceca3bdde4d/4032130117.xls?version=1.0",
}
OUT_DIR = schema.RAW_DIR / "cesko" / "czso_handbook2012_timeline"

SOURCE_MD = """# ČSÚ — Demographic Handbook 2012 (Demografická příručka 2012), table 1-17 (timeline)

- **Publisher**: Czech Statistical Office (Český statistický úřad, ČSÚ).
- **Page**: https://csu.gov.cz/produkty/demograficka-prirucka-2012-xwafiyp4ne (saved as `page.html`).
- **Table**: 1-17 "Obyvatelstvo podle národnosti a mateřského jazyka podle výsledků sčítání lidu v letech 1970,
  1991, 2001 a 2011" / "Population by ethnicity and mother language by 1970, 1991, 2001 and 2011 censuses"
  (bilingual; one block per census, rows = mother tongue, columns = ethnicity, first column "celkem / Total").
- **Download date**: {date}
- **Licence**: https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu (ČSÚ terms
  of use: free re-use with the source cited). Source to cite: Czech Statistical Office (ČSÚ), Demographic
  Handbook 2012 (census results of 2001 and 2011).
- **Reference dates**: censuses of 1 March 2001 (permanently resident population, including foreigners with
  long-term residence) and 26 March 2011 (usually resident population). "." = not published separately in that
  census (included in "Ostatní / Other"); in 2011 "Ostatní" includes persons with two mother tongues (footnote 3).
- **Use**: mother tongue of the Czech Republic in 2001 for the timeline (QUESTIONS.md Q84). The blocks of 1970
  and 1991 are not used (1991 comes from the census tables themselves, `cesko/czso_census1991_timeline`); the
  block of 2011 is only a cross-check: the 2011 mother tongue comes by kraj from Tab. 614 of the census volumes
  (`cesko/czso_census2011_timeline`).
  Transform: `pipeline/transform_czso_handbook2012_timeline.py`.
- **Files** (size, SHA-256, URL):
{files}
"""


def main() -> int:
    tl.download(OUT_DIR, FILES, SOURCE_MD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
