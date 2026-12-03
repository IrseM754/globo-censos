r"""Download the "Population" chapter of the Statistical Yearbook of the Republic of Macedonia 2014 (State Statistical
Office), whose table T-03.01.3 publishes the national totals by declared ethnic affiliation of every census from
1953 to 2002, the census of 1994 included, for the first step of the timeline (QUESTIONS.md Q125: the last census up
to 2000; Q130.7: a publication with the published national total, so that no settlement is summed).

  Statistical Yearbook of the Republic of Macedonia, 2014, chapter 03 "Население / Population" (bilingual PDF with a
  text layer), page 67: "T-03.01.3: Население според припадноста кон етничка заедница, по пописи /
  Population according to declared ethnic affiliation, by censuses" (1953, 1961, 1971, 1981, 1991, 1994, 2002).

The page with the table is found by its title and saved as text (`pdftotext -table -enc UTF-8`, Xpdf 4; Git for
Windows ships it in /mingw64/bin).

Searched and not found for 1994 (2026-12-03): national totals by mother tongue or religion (the chapter has none;
MakStat's database only has the 1994 ethnic affiliation by settlement), and regional figures in today's units.

Licence: no reuse licence found on the SSO site (as for the 2002 and 2021 censuses, QUESTIONS.md Q15): the raw
files are NOT versioned (.gitignore) and are regenerated with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_makstat_north_macedonia_census1994_timeline.py
Writes data/raw/severna_makedonija/makstat_census1994_timeline/{godisnik2014_03.pdf, godisnik2014_T-03.01.3.txt,
SOURCE.md}.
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

URL = "https://www.stat.gov.mk/publikacii/pdfsg2014/03-naselenie-population.pdf"
OUT_DIR = schema.RAW_DIR / "severna_makedonija" / "makstat_census1994_timeline"
PDF, TXT = "godisnik2014_03.pdf", "godisnik2014_T-03.01.3.txt"
TITLE, TOTAL_ROW = "T-03.01.3: Population according to declared ethnic affiliation, by censuses", "ВКУПНО"

SOURCE_MD = """# SSO — Statistical Yearbook of the Republic of Macedonia 2014, table T-03.01.3: population according to declared ethnic affiliation, by censuses (timeline, census 1994)

- **Publisher**: State Statistical Office of the Republic of North Macedonia (SSO; then "of the Republic of
  Macedonia").
- **Publication**: Statistical Yearbook of the Republic of Macedonia, 2014, chapter 03 "Население / Population",
  table "T-03.01.3: Население според припадноста кон етничка заедница, по пописи / Population according to declared
  ethnic affiliation, by censuses" (censuses of 1953, 1961, 1971, 1981, 1991, 1994 and 2002; PDF page {page} of the
  chapter, printed page 67). Footnote 1 of the columns 1991 and 1994: "Enumerated and estimated population".
- **URL**: {url}
- **Download date**: {date}
- **Licence**: no reuse licence found (as for the 2002 and 2021 censuses, QUESTIONS.md Q15): shown citing the SSO;
  **raw files not versioned** (`*.pdf`, `*.txt`); regenerate with
  `pipeline/download_makstat_north_macedonia_census1994_timeline.py`.
- **Reference year**: 1994 (column "1994": census of 1994; the table prints no day; total population by the
  concept of usual residents, methodological notes of the chapter).
- **Files** (not versioned; text = `pdftotext -table -enc UTF-8` of the page with the table, {tool}):
{files}
- **Use**: ethnicity of North Macedonia at the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_makstat_north_macedonia_census1994_timeline.py`.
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
    text = subprocess.run([tool, "-table", "-enc", "UTF-8", str(OUT_DIR / PDF), "-"], capture_output=True,
                          check=True).stdout.decode("utf-8")
    pages = [(i, p) for i, p in enumerate(text.split("\f"), 1) if TITLE in p and TOTAL_ROW in p]
    if len(pages) != 1:
        raise ValueError(f"table T-03.01.3 found on {len(pages)} pages")
    page, body = pages[0]
    txt = body.replace("\r\n", "\n").encode("utf-8")
    (OUT_DIR / TXT).write_bytes(txt)
    version = subprocess.run([tool, "-v"], capture_output=True).stderr.decode("utf-8", "replace").splitlines()[0]
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        page=page, url=URL, date=dt.date.today().isoformat(), tool=version.strip(),
        files="\n".join([tl.file_line(PDF, pdf), tl.file_line(TXT, txt)])), encoding="utf-8")
    print(PDF, len(pdf), "bytes; table on page", page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
