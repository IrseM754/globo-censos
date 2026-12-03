"""Download the Croatian 1991 census figures republished by the Croatian Bureau of Statistics (DZS) in the summary
tables of the 2011 census, for the first position of the timeline (year 2000; QUESTIONS.md Q125).

The 2011 census results (https://web.dzs.hr/Hrv/censuses/census2011/results/censustabshtm.htm) include comparison
tables of the whole country over several censuses:
  usp_03  "3. Stanovništvo prema narodnosti, popisi 1971. - 2011."            (ethnicity; 1991 column used)
  usp_05  "5. Stanovništvo prema materinskom jeziku, popisi 1991., 2001. i 2011." (mother tongue; 1991 column used)
in a Croatian (..._HR.htm) and an English (..._EN.htm) edition. Table usp_04 (religion) only has 2001 and 2011, so
religion has no figure up to 2000 here. No table by county exists for 1991 on the present counties.

Usage:  .venv\\Scripts\\python.exe pipeline/download_dzs_croatia_census1991_timeline.py
Writes data/raw/hrvatska/dzs_census1991_timeline/{usp_03_HR.htm, usp_03_EN.htm, usp_05_HR.htm, usp_05_EN.htm, SOURCE.md}.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

OUT_DIR = schema.RAW_DIR / "hrvatska" / "dzs_census1991_timeline"
BASE = "https://web.dzs.hr/{folder}/censuses/census2011/results/htm/usp_{table}_{lang}.htm"
FILES = {f"usp_{table}_{lang}.htm": BASE.format(folder=folder, table=table, lang=lang)
         for table in ("03", "05") for folder, lang in (("Hrv", "HR"), ("Eng", "EN"))}

SOURCE_MD = """# DZS — Census 2011 summary tables: population by ethnicity (1971-2011) and by mother tongue (1991-2011); 1991 columns (timeline)

- **Publisher**: Croatian Bureau of Statistics (Državni zavod za statistiku, DZS).
- **Pages**: Census of Population, Households and Dwellings 2011, results in HTML
  (https://web.dzs.hr/Hrv/censuses/census2011/results/censustabshtm.htm), tables "3. Stanovništvo prema narodnosti,
  popisi 1971. - 2011." and "5. Stanovništvo prema materinskom jeziku, popisi 1991., 2001. i 2011.", Croatian and
  English editions.
- **Download date**: {date}
- **Licence**: DZS asks users to state the source (as `../dzs_census2021/SOURCE.md`). Source: Croatian Bureau of
  Statistics (DZS), Census of Population, Households and Dwellings 2011 (comparison with earlier censuses).
- **Reference date of the figures used**: census of 31 March 1991 (column "Popis 1991."), Republic of Croatia.
- **Layout**: HTML table (windows-1250); one row per category, columns = number and % for each census; thousands
  separator ".", "…" = not presented in that census (footnotes: Bosniaks were not presented as a national minority
  before 2001; "Ostali" = all other declarations not listed).
- **Use**: 1991 figures for the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_dzs_croatia_census1991_timeline.py`.
- **Files** (size, SHA-256, URL):
{files}
"""


def main() -> int:
    got = tl.download(OUT_DIR, FILES, SOURCE_MD)
    for name, content in got.items():
        if b"1991" not in content or b"<table" not in content.lower():
            raise ValueError(f"{name}: not the expected table")
    return 0


if __name__ == "__main__":
    sys.exit(main())
