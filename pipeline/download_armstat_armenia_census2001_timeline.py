"""Download the national tables of the 2001 Population Census of the Republic of Armenia (Armstat) with ethnicity,
mother tongue, citizenship and place of birth, for the timeline (QUESTIONS.md Q84, Q125).

  5.2  De jure population (urban, rural) by ethnicity and languages (ethnicity x mother tongue)
  6.2  De jure population by country of citizenship, duration of residence, sex and age
  6.3  De jure population by place of birth (marzes of RA and foreign countries), sex and age
All three are printed for the Republic of Armenia as a whole (trilingual: Armenian, English, Russian).

Each PDF is also converted to `<name>.txt` with `pdftotext -raw -enc UTF-8` (Xpdf; Git for Windows ships
/mingw64/bin/pdftotext): the transform reads the text.

Usage:  .venv\\Scripts\\python.exe pipeline/download_armstat_armenia_census2001_timeline.py
Writes data/raw/armenia/armstat_census2001_timeline/{page.html, 5.2.pdf, 6.2.pdf, 6.3.pdf, the .txt, SOURCE.md}.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

PAGE = "https://armstat.am/en/?nid=748"
BASE = "https://armstat.am/census2001/pdfs/"
TABLES = {"5.2": "52.pdf", "6.2": "62.pdf", "6.3": "63.pdf"}
FILES = {"page.html": PAGE} | {f"{t}.pdf": BASE + name for t, name in TABLES.items()}
OUT_DIR = schema.RAW_DIR / "armenia" / "armstat_census2001_timeline"

SOURCE_MD = """# Armstat — 2001 Population Census of the Republic of Armenia, national tables 5.2, 6.2, 6.3 (timeline)

- **Publisher**: Statistical Committee of the Republic of Armenia (Armstat; in 2003, National Statistical Service).
- **Page**: https://armstat.am/en/?nid=748 ("The Results of 2001 Population Census of RA", saved as `page.html`);
  one PDF per table, trilingual (Armenian, English, Russian).
- **Tables**: 5.2 "De Jure Population (Urban, Rural) by Ethnicity and Languages" (ethnicity by mother tongue);
  6.2 "The Division of De Jure Population by Country of Citizenship, Duration of Residing in Permanent Place of
  Residence, Sex and Age"; 6.3 "De Jure Population by the Place of Birth (marzes of RA and foreign countries), Sex
  and Age". De jure (permanent) population, Republic of Armenia as a whole.
- **Reference date**: 10 October 2001 (census moment).
- **Download date**: {date}
- **Licence**: no open licence ("By using the website, please refer to Statistical Committee RA. All rights
  reserved."): shown citing Armstat; **PDFs and their texts not versioned**; regenerate with
  `pipeline/download_armstat_armenia_census2001_timeline.py`. Permission to be asked in Phase 7.
- **Text**: `<table>.txt` = `pdftotext -raw -enc UTF-8` of each PDF. The Armenian and Russian labels use legacy
  fonts and come out as Latin-1 letters; the English labels and the figures are plain text.
- **Use**: ethnicity, mother tongue, citizenship and place of birth of Armenia in 2001 for the timeline
  (QUESTIONS.md Q84); whole country only. Transform: `pipeline/transform_armstat_armenia_census2001_timeline.py`.
- **Files** (size, SHA-256, URL; not versioned except `page.html`):
{files}
"""


def main() -> int:
    tool = shutil.which("pdftotext")
    if not tool:
        print("pdftotext not found (Xpdf command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    tl.download(OUT_DIR, FILES, SOURCE_MD)
    for table in TABLES:
        pdf = OUT_DIR / f"{table}.pdf"
        subprocess.run([tool, "-raw", "-enc", "UTF-8", str(pdf), str(pdf.with_suffix(".txt"))], check=True)
        print(pdf.with_suffix(".txt").name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
