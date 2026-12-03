"""Download the Hungarian census of 1 January 1990 figures on mother tongue and nationality (KSH), for the first
position of the timeline (year 2000; QUESTIONS.md Q125).

The 2011 census publication "Területi adatok" / "Regional data" (https://www.ksh.hu/nepszamlalas/tablak_teruleti_00,
_01 ... _20 = the country, Budapest and the 19 counties) has the retrospective table
  1.1.6.1 "A népesség anyanyelv, nemzetiség és nemek szerint" / "Population by mother tongue, nationality and sex"
with the censuses 1930, 1970, 1980, 1990, 2001 and 2011 (mother tongue) and 1980-2011 (nationality), one xls per
territory in a Hungarian (docs/tablak/teruleti/XX/XX_1_1_6_1.xls) and an English edition
(docs/tables/regional/XX/XX_1_1_6_1_en.xls). The territory of each file is named by the index pages already saved by
download_ksh_hungary_census2001_2011_timeline.py (index_XX.html), which are downloaded again here.
Religion was not asked in 1990 (table 1.1.7.1 has 1930, 1949, 2001, 2011) and table 1.1.2.2 (citizenship) has no
1990 column, so those modes have no figure up to 2000.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ksh_hungary_census1990_timeline.py
Writes data/raw/magyarorszag/ksh_census1990_timeline/{hu,en}_XX_1_1_6_1.xls, index_XX.html, SOURCE.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

OUT_DIR = schema.RAW_DIR / "magyarorszag" / "ksh_census1990_timeline"
BASE = "https://www.ksh.hu/nepszamlalas"
TABLE = "1_1_6_1"
TERRITORIES = [f"{i:02d}" for i in range(21)]     # 00 = Hungary, 01 = Budapest, 02-20 = counties

SOURCE_MD = """# KSH — Population Census 2011, regional data: mother tongue and nationality 1930-2011; rows of the 1990 census (timeline)

- **Publisher**: Hungarian Central Statistical Office (Központi Statisztikai Hivatal, KSH).
- **Page**: https://www.ksh.hu/nepszamlalas/tablak_teruleti_00 ("Területi adatok", 2011 census; `_01` ... `_20` =
  Budapest and the 19 counties; saved as `index_XX.html`), table 1.1.6.1 "A népesség anyanyelv, nemzetiség és nemek
  szerint" (English edition: "Population by mother tongue, nationality and sex").
- **Download date**: {date}
- **Licence**: https://www.ksh.hu/copyright_eng (HCSO terms of use: all content of ksh.hu, including tables, is
  free to use with the source cited). Source to cite: Hungarian Central Statistical Office, Population Census 2011.
- **Reference date of the figures used**: census of 1 January 1990 (columns "1990"); territories as in the 2011
  census publication.
- **Layout**: one sheet; blocks "Férfi" / "Nő" / "Összesen" (male, female, total); rows = Hungarian, the domestic
  nationalities, Arabic, Chinese, Russian, Vietnamese, other, "did not wish to answer" (2001 and 2011 only),
  "Összesen" (answers) and "Népesség" (population); columns = mother tongue 1930, 1970, 1980, 1990, 2001, 2011 and
  nationality 1980, 1990, 2001, 2011. ".." = not available / not published separately, "–" = not applicable.
- **Use**: 1990 figures for the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_ksh_hungary_census1990_timeline.py`.
- **Files** (size, SHA-256, URL):
{files}
"""


def main() -> int:
    files = {}
    for xx in TERRITORIES:
        files[f"index_{xx}.html"] = f"{BASE}/tablak_teruleti_{xx}"
        files[f"hu_{xx}_{TABLE}.xls"] = f"{BASE}/docs/tablak/teruleti/{xx}/{xx}_{TABLE}.xls"
        files[f"en_{xx}_{TABLE}.xls"] = f"{BASE}/docs/tables/regional/{xx}/{xx}_{TABLE}_en.xls"
    tl.download(OUT_DIR, files, SOURCE_MD, pause=0.5)
    return 0


if __name__ == "__main__":
    sys.exit(main())
