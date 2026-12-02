"""Download the Czech 2001 census (ČSÚ, SLDB 2001, census moment 1 March 2001) basic results by kraj, for the timeline
(QUESTIONS.md Q84).

ČSÚ's data publication "Sčítání lidu, domů a bytů k 1. 3. 2001 - základní informace o okresech a krajích" (code
e-4107-03, 12 May 2003, definitive results) has, for the Czech Republic, every kraj and every okres, the same table
111 "Obyvatelstvo podle pohlaví a podle druhu pobytu, státního občanství, způsobu bydlení, národnosti a náboženského
vyznání". It is published as a PDF only; the PDF is converted to text with `pdftotext -table -enc UTF-8` (Xpdf 4; Git
for Windows ships it in /mingw64/bin), which keeps every table row on one line, and the text is saved next to it. ČSÚ publishes no English edition of it; the English names of the same
categories are taken from ČSÚ's bilingual SLDB 2001 tables of the Moravian-Silesian regional office (A.2 citizenship,
A.6 religion, D.1 selected data by kraj), saved alongside for that purpose only (no figure is read from them).

Usage:  .venv\\Scripts\\python.exe pipeline/download_czso_czechia_census2001_timeline.py
Writes data/raw/cesko/czso_census2001_timeline/{files below, SOURCE.md}.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://csu.gov.cz/datove-publikace-ze-scitani-2001"
LABELS_PAGE = "https://csu.gov.cz/msk/vysledky-sldb-2001-podle-kraju"
LICENCE = "https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu"
FILES = {   # saved name: URL
    "e-4107-03.pdf": "https://csu.gov.cz/docs/107516/d12657ed-36b7-01c2-0e07-87cc31ca1544/e-4107-03.pdf",
    "810pa02.xls": "https://csu.gov.cz/docs/107815/966b731c-a7e7-c761-de1a-472903fa3ae9/810pa02.xls",
    "810pa06.xls": "https://csu.gov.cz/docs/107815/7e149ece-6558-5b7c-7e1c-80185118ad07/810pa06.xls",
    "810pd01.xls": "https://csu.gov.cz/docs/107815/d387f991-a110-5377-015f-31b8ba545034/810pd01.xls",
}
OUT_DIR = schema.RAW_DIR / "cesko" / "czso_census2001_timeline"
USER_AGENT = "globo-censos data pipeline"

SOURCE_MD = """# ČSÚ — Population and Housing Census 2001 (SLDB 2001): basic information on districts and regions (timeline)

- **Page**: {page} ("Datové publikace ze sčítání 2001"; saved as `page.html`), publication "Základní informace o
  okresech a krajích" (code e-4107-03, ČSÚ, 12 May 2003, definitive results).
- **English labels**: {labels_page} ("Výsledky SLDB 2001 podle krajů", ČSÚ regional office Ostrava; saved as
  `page_labels.html`): bilingual tables A.2 (citizenship), A.6 (religion) and D.1 (selected data by kraj), used only
  for the official English names of the categories.
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: {licence} (ČSÚ terms of use: free re-use with the source cited). Source to cite: Czech Statistical
  Office (ČSÚ), Population and Housing Census 2001.
- **Reference date**: census moment, midnight 28 February / 1 March 2001; usually resident population (persons with
  permanent or long-term residence); territorial and administrative structure of 1 March 2001.
- **Text**: `e-4107-03.txt` = `pdftotext -table -enc UTF-8 e-4107-03.pdf` ({tool}).
- **Layout**: `e-4107-03.pdf`, one double page per territory (Czech Republic, 14 kraje, 77 okresy); the left page is
  table 111 (columns: males, females, total, % of total). Used: rows "Osoby se státním občanstvím" (Czech Republic,
  Slovak Republic, EU states, other), "Obyvatelstvo podle národnosti" (12 rows) and "Obyv. podle náboženského vyznání"
  (believers, of whom 8 churches and "ostatní a nepřesně určené"; no religion; not stated).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_czso_czechia_census2001_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=300, headers={"User-Agent": USER_AGENT})
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10)
    raise AssertionError


def main() -> int:
    tool = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    if not Path(tool).exists() and not shutil.which(tool):
        print("pdftotext not found (Xpdf/Poppler command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    version = subprocess.run([tool, "-v"], capture_output=True, text=True)
    tool_version = (version.stdout or version.stderr).splitlines()[0].strip()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls, files = [], []
    for name, url in [("page.html", PAGE), ("page_labels.html", LABELS_PAGE), *FILES.items()]:
        content = get(url)
        if name.endswith(".pdf") and not content.startswith(b"%PDF"):
            raise ValueError(f"{url}: not a PDF file")
        if name.endswith(".xls") and not content.startswith(b"\xd0\xcf\x11\xe0"):
            raise ValueError(f"{url}: not an Excel 97 file")
        (OUT_DIR / name).write_bytes(content)
        urls.append(f"  - {url}")
        files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
        print(name, len(content), "bytes")
        if name.endswith(".pdf"):
            txt = OUT_DIR / name.replace(".pdf", ".txt")
            subprocess.run([tool, "-table", "-enc", "UTF-8", str(OUT_DIR / name), str(txt)], check=True)
            data = txt.read_bytes()
            files.append(f"  - `{txt.name}` ({len(data)} bytes) — {hashlib.sha256(data).hexdigest()}")
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, labels_page=LABELS_PAGE, urls="\n".join(urls), date=dt.date.today().isoformat(),
                         licence=LICENCE, tool=tool_version, files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
