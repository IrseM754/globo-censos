r"""Download MONSTAT's Statistical Yearbook of Montenegro 2010, whose table 4-7 republishes the population by
national or ethnic affiliation of the censuses of 1981, 1991 and 2003, for the first step of the timeline
(QUESTIONS.md Q125: the last census up to 2000; Q125.2 = A: republications by the present statistical office).

  Statistički godišnjak Crne Gore 2010 / Statistical Yearbook of Montenegro 2010 (bilingual, one PDF with a text
  layer), chapter 4 "Stanovništvo / Population", page 42:
  "4 - 7. STANOVNIŠTVO PREMA NACIONALNOJ ILI ETNIČKOJ PRIPADNOSTI - POPIS 1981, 1991. i 2003. GODINE /
   POPULATION BY NATIONALITY OR ETHNIC AFFILIATION - CENSUSES 1981, 1991 AND 2003"

The PDF is saved as published; the page with the table is found by its title and saved as text
(`pdftotext -layout -enc UTF-8`, Xpdf 4; Git for Windows ships it in /mingw64/bin).

Searched and not found for 1991 (2026-12-03): religion and mother tongue (the yearbooks and the 2003 census books
only give them for 2003), and any figure by municipality.

Licence: MONSTAT terms of use, CC BY 4.0: raw files versioned (QUESTIONS.md Q119.1).

Usage:  .venv\Scripts\python.exe pipeline/download_monstat_montenegro_census1991_timeline.py
Writes data/raw/crna_gora/monstat_census1991_timeline/{godisnjak2010.pdf, godisnjak2010_table4-7.txt, SOURCE.md}.
"""
from __future__ import annotations

import datetime as dt
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

URL = "https://www.monstat.org/userfiles/file/publikacije/Statisticki%20godi%C5%A1njak%20CG.-2010,%20za%20WEB.pdf"
OUT_DIR = schema.RAW_DIR / "crna_gora" / "monstat_census1991_timeline"
PDF, TXT = "godisnjak2010.pdf", "godisnjak2010_table4-7.txt"
TITLE = "4 – 7. STANOVNIŠTVO PREMA NACIONALNOJ ILI ETNIČKOJ"
CENSUS_DATE = "31.03.1991"

SOURCE_MD = """# MONSTAT — Statistical Yearbook of Montenegro 2010, table 4-7: population by national or ethnic affiliation, censuses 1981, 1991 and 2003 (timeline)

- **Publisher**: Statistical Office of Montenegro (MONSTAT; in 2010 "Zavod za statistiku Crne Gore").
- **Publication**: Statistički godišnjak Crne Gore 2010 / Statistical Yearbook of Montenegro 2010 (bilingual,
  Podgorica 2010), chapter 4 "Stanovništvo / Population", table "4 - 7. Stanovništvo prema nacionalnoj ili etničkoj
  pripadnosti - Popis 1981, 1991. i 2003. godine / Population by nationality or ethnic affiliation - Censuses 1981,
  1991 and 2003" (PDF page {page}).
- **URL**: {url}
- **Download date**: {date}
- **Licence**: MONSTAT terms of use (https://www.monstat.org/eng/page.php?id=2242&pageid=1): data and publications
  on the MONSTAT website may be freely used, reproduced and further distributed citing MONSTAT as the source;
  CC BY 4.0 unless otherwise stated. Raw files versioned (QUESTIONS.md Q119.1).
- **Reference date**: 31 March 1991 (column "1991"; the census date is printed in the same yearbook, housing
  chapter: "31.03.1981. i 31.03.1991. prikupljeni su popisima stanovništva"). The 1991 census counted as permanent
  population also the citizens working or staying abroad (methodological notes of the yearbook).
- **Files** (text = `pdftotext -layout -enc UTF-8` of the page with the table, {tool}):
{files}
- **Use**: ethnicity of Montenegro at the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_monstat_montenegro_census1991_timeline.py`.
"""


def main() -> int:
    tool = shutil.which("pdftotext")
    if not tool:
        print("pdftotext not found (Xpdf/Poppler command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf = tl.get(URL, timeout=600)
    if not pdf.startswith(b"%PDF"):
        raise ValueError("not a PDF")
    (OUT_DIR / PDF).write_bytes(pdf)
    text = subprocess.run([tool, "-layout", "-enc", "UTF-8", str(OUT_DIR / PDF), "-"], capture_output=True,
                          check=True).stdout.decode("utf-8")
    pages = [(i, p) for i, p in enumerate(text.split("\f"), 1) if TITLE in p]
    if len(pages) != 1:
        raise ValueError(f"table 4-7 found on {len(pages)} pages")
    page, body = pages[0]
    txt = body.replace("\r\n", "\n").encode("utf-8")
    (OUT_DIR / TXT).write_bytes(txt)
    if CENSUS_DATE not in text:
        raise ValueError(f"census date {CENSUS_DATE} not found in the yearbook")
    version = subprocess.run([tool, "-v"], capture_output=True).stderr.decode("utf-8", "replace").splitlines()[0]
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        page=page, url=URL, date=dt.date.today().isoformat(), tool=version.strip(),
        files="\n".join([tl.file_line(PDF, pdf), tl.file_line(TXT, txt)])), encoding="utf-8")
    print(PDF, len(pdf), "bytes; table on page", page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
