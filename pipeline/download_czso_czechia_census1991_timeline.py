"""Download the Czech results of the census of 3 March 1991 (ČSÚ, "Sčítání lidu, domů a bytů 1991", source work
"pramenné dílo" republished as workbooks), for the first position of the timeline (year 2000; QUESTIONS.md Q125).

ČSÚ republishes the tables of the 1991 source work for the Czech Republic as xls + PDF on
https://csu.gov.cz/obyvatelstvo1991 (population tables) and https://csu.gov.cz/uzemni-prehledy1991 (territorial
overviews by okres). Downloaded:
  tab06    Tab. 6    population by nationality, mother tongue and sex (Czech Republic)
  tab07    Tab. 7    population by nationality, sex, age group and citizenship (Czech Republic)
  tab08_1  Tab. 8/1  population by sex, age group and the mother's place of permanent residence at the time of birth
  tab09    Tab. 9    population by religion, age group and sex (Czech Republic)
  tab81    Tab. 81   population by religion, by okres
  tab84_1  Tab. 84/1 population by nationality, by okres
The two index pages are saved too (they carry the table titles).

Usage:  .venv\\Scripts\\python.exe pipeline/download_czso_czechia_census1991_timeline.py
Writes data/raw/cesko/czso_census1991_timeline/{files below, SOURCE.md}.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

OUT_DIR = schema.RAW_DIR / "cesko" / "czso_census1991_timeline"
DOCS = "https://csu.gov.cz/docs/107516/"
FILES = {
    "page_obyvatelstvo1991.html": "https://csu.gov.cz/obyvatelstvo1991",
    "page_uzemni_prehledy1991.html": "https://csu.gov.cz/uzemni-prehledy1991",
    "tab06.xls": DOCS + "8c51c630-9318-6362-4f5a-c529d26dda50/tab06.xls?version=1.0",
    "tab07.xls": DOCS + "f9983525-f01e-f7ca-f59a-6c4f17b367cd/tab07.xls?version=1.0",
    "tab08_1.xls": DOCS + "669dd3c9-25a4-19a6-8b79-e50febb096ce/tab08_1.xls?version=1.0",
    "tab09.xls": DOCS + "d7a560bd-a589-7402-aa9e-963335cd8fe2/tab09.xls?version=1.0",
    "tab81.xls": DOCS + "8395a01b-cc1a-70ba-15e0-7bd200c7846d/tab81.xls?version=1.0",
    "tab84_1.xls": DOCS + "e046b9bd-4037-d220-7f1f-c681f3e1a753/tab84_1.xls?version=1.0",
}

SOURCE_MD = """# ČSÚ — Population and Housing Census 1991 (SLDB 1991): tables of the source work for the Czech Republic (timeline)

- **Publisher**: Czech Statistical Office (Český statistický úřad, ČSÚ).
- **Pages**: https://csu.gov.cz/obyvatelstvo1991 ("Obyvatelstvo", tables 1-21 of the 1991 census source work) and
  https://csu.gov.cz/uzemni-prehledy1991 ("Územní přehledy", tables 77-91 by okres); saved as
  `page_obyvatelstvo1991.html` and `page_uzemni_prehledy1991.html`.
- **Download date**: {date}
- **Licence**: https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu (ČSÚ terms
  of use: free re-use with the source cited). Source to cite: Czech Statistical Office (ČSÚ), Population and Housing
  Census 1991.
- **Reference date**: census moment, midnight 2/3 March 1991; permanently resident population; okresy of 1991.
- **Tables**: Tab. 6 (nationality by mother tongue and sex), Tab. 7 (nationality by sex, age group and
  citizenship), Tab. 8/1 (mother's place of permanent residence at the time of birth = place of birth), Tab. 9
  (religion by age group and sex) for the Czech Republic; Tab. 81 (religion) and Tab. 84/1 (nationality) by okres,
  with a row "ČR celkem". "-" = zero.
- **Use**: 1991 figures for the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_czso_czechia_census1991_timeline.py`.
- **Files** (size, SHA-256, URL):
{files}
"""


def main() -> int:
    tl.download(OUT_DIR, FILES, SOURCE_MD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
