"""Download the Serbian 1991 census figures republished by the Statistical Office of the Republic of Serbia (SORS /
RZS) in book 4 of the 2011 census, for the first position of the timeline (year 2000; QUESTIONS.md Q125).

Book 4 of the 2011 Census of Population, Households and Dwellings, "Вероисповест, матерњи језик и национална
припадност" / "Religion, mother tongue and ethnicity" (SORS, Belgrade 2013; bilingual Serbian/English PDF with a text
layer, publikacije.stat.gov.rs/G2013/Pdf/G20134002.pdf) has three comparison tables for the Republic of Serbia:
  A1  population by religion, censuses 1953, 1991, 2002, 2011
  A2  population by mother tongue, censuses 1953, 1971-2011
  A3  population by ethnicity, censuses 1948-2011
From 1991 on they exclude AP Kosovo and Metohija (the 1991 census was boycotted by most of the Albanian population).
For 1991, A1 and A2 give the enumerated population only (7 759 571) and A3 includes SORS's estimates for the
municipalities of Bujanovac and Preševo (7 822 795); see the footnotes of the tables.

The PDF is converted with `pdftotext -raw -enc UTF-8` (Xpdf 4; Git for Windows ships it in /mingw64/bin), which keeps
every table row on one line, and the text is saved next to it.

SORS terms of use allow reuse with the source cited, so the files are versioned.

Usage: .venv\\Scripts\\python.exe pipeline/download_rzs_serbia_census1991_timeline.py
Writes data/raw/srbija/rzs_census1991_timeline/{G20134002.pdf, G20134002.txt, SOURCE.md}.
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

URL = "https://publikacije.stat.gov.rs/G2013/Pdf/G20134002.pdf"
OUT_DIR = schema.RAW_DIR / "srbija" / "rzs_census1991_timeline"

SOURCE_MD = """# SORS — 2011 Census book 4 "Religion, mother tongue and ethnicity": comparison tables with the 1991 census (timeline)

- **Publisher**: Statistical Office of the Republic of Serbia (Републички завод за статистику, SORS / RZS).
- **Publication**: 2011 Census of Population, Households and Dwellings in the Republic of Serbia, book 4
  "Вероисповест, матерњи језик и национална припадност - подаци по општинама и градовима" / "Religion, mother
  tongue and ethnicity - data by municipalities and cities", Belgrade 2013; tables A1 (religion, censuses 1953,
  1991, 2002, 2011), A2 (mother tongue, 1953, 1971-2011) and A3 (ethnicity, 1948-2011) of the introductory chapter.
- **URL**: {url}
- **Download date**: {date}
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): data "may be downloaded, reproduced,
  distributed, shared, and used for commercial and non-commercial purposes (unless otherwise indicated), provided
  that any changes to the data are clearly indicated" and SORS is cited. Changes made by this project: reshaping to
  a common table and computing shares. Source to cite: Statistical Office of the Republic of Serbia, 2011 Census of
  Population, Households and Dwellings (comparative overview of earlier censuses).
- **Reference date of the figures used**: census of 31 March 1991, Republic of Serbia without AP Kosovo and
  Metohija. Footnotes of the tables: A1 and A2 give for 1991 "only the data for the enumerated population" (no
  actual data for the municipalities of Bujanovac and Preševo, where most of the Albanian population boycotted the
  census); A3 gives for 1991 "estimated data" (estimates worked out by SORS for those two municipalities only).
- **Text**: `G20134002.txt` = `pdftotext -raw -enc UTF-8 G20134002.pdf` ({tool}).
- **Use**: 1991 figures for the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_rzs_serbia_census1991_timeline.py`.
- **Files** (size, SHA-256):
{files}
"""


def main() -> int:
    tool = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    if not Path(tool).exists() and not shutil.which(tool):
        print("pdftotext not found (Xpdf/Poppler command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    version = subprocess.run([tool, "-v"], capture_output=True, text=True)
    tool_version = (version.stdout or version.stderr).splitlines()[0].strip()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    content = tl.get(URL, timeout=600)
    if not content.startswith(b"%PDF"):
        raise ValueError(f"{URL}: not a PDF file")
    pdf, txt = OUT_DIR / "G20134002.pdf", OUT_DIR / "G20134002.txt"
    pdf.write_bytes(content)
    subprocess.run([tool, "-raw", "-enc", "UTF-8", str(pdf), str(txt)], check=True)
    text = txt.read_bytes()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(url=URL, date=dt.date.today().isoformat(), tool=tool_version,
                         files="\n".join([tl.file_line(pdf.name, content), tl.file_line(txt.name, text)])),
        encoding="utf-8")
    print(pdf.name, len(content), "bytes;", txt.name, len(text), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
