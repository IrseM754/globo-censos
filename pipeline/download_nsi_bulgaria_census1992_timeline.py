r"""Download NSI's comparative table of the Bulgarian population by religion and census year (with the census of
4 December 1992), for the first step of the timeline (QUESTIONS.md Q125: the last census up to 2000).

NSI's 2001 census pages (www.nsi.bg/Census/, "Окончателни резултати от преброяване 2001" -> "Население") include
the article "Структура на населението по вероизповедание" (StrReligion.htm, static HTML, windows-1251, Bulgarian
only: the English edition of the site does not have this page), whose second table "Население по вероизповедание и
години на преброявания" gives the national figures of the censuses of 1910-1946, 1992 and 2001.

Searched and not found for 1992 (2026-12-03): no official machine-readable table with the 1992 counts by ethnic
group or by mother tongue (NSI's 2001 pages Ethnos.htm / MotherTongue.htm and the comparative tables SrTables.htm
have none; the 2011 and 2021 census reports and the Statistical Reference Book 2012 only give percentages in
charts), and nothing by district.

The census date (4.12.1992) is printed in NSI's comparative tables by census year of the same site (SrTables.htm,
"Сравнителни таблици по години на преброявания"), saved too; no figure is taken from it.

Usage:  .venv\Scripts\python.exe pipeline/download_nsi_bulgaria_census1992_timeline.py
Writes data/raw/balgariya/nsi_census1992_timeline/{StrReligion.htm, SrTables.htm, SOURCE.md}.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
from download_nsi_bulgaria_census2001_timeline import LICENCE  # noqa: E402

URL = "https://www.nsi.bg/Census/StrReligion.htm"
DATE_URL = "https://www.nsi.bg/Census/SrTables.htm"
CENSUS_DATE = "4.12.1992"
OUT_DIR = schema.RAW_DIR / "balgariya" / "nsi_census1992_timeline"

SOURCE_MD = """# NSI — Population by religion and census year, with the census of 4 December 1992 (timeline)

- **Page**: https://www.nsi.bg/Census/CensusList1.htm (National Statistical Institute, Bulgaria, "Окончателни
  резултати от преброяване 2001" → "Население" → "Структура на населението по вероизповедание"). Bulgarian only.
- **Download date**: {date}
- **Licence**: """ + LICENCE + """ (re-use with the source cited). Source to cite: National Statistical Institute.
- **Reference date**: 4 December 1992 (census date "4.12.1992" as printed in NSI's comparative tables by census
  year, `SrTables.htm`, saved only for the date), column "1992" of the second table "Население по
  вероизповедание и години на преброявания" (national figures of the censuses of 1910, 1920, 1926, 1934, 1946, 1992
  and 2001; block "Брой" = counts, block "Структура - %" = percentages).
- **Use**: religion of Bulgaria at the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_nsi_bulgaria_census1992_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    got = tl.download(OUT_DIR, {"StrReligion.htm": URL, "SrTables.htm": DATE_URL}, SOURCE_MD)
    if b"1992" not in got["StrReligion.htm"]:
        raise ValueError("StrReligion.htm: no 1992 column")
    if CENSUS_DATE.encode("ascii") not in got["SrTables.htm"]:
        raise ValueError(f"SrTables.htm: census date {CENSUS_DATE} not found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
