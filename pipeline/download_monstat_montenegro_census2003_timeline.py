"""Download the Montenegrin 2003 census books on ethnicity, religion and mother tongue (MONSTAT, no key), for the
timeline (QUESTIONS.md Q84).

Page "Population census 2003" (https://www.monstat.org/eng/page.php?id=184&page_id=184) links the publication
`Popis01a.zip`; the other books of the same series sit next to it in the same folder:

  Popis01a.zip  Book 1 "National or ethnic affiliation - data by settlements and municipalities" (bilingual
                Montenegrin Latin / English, September 2004): table "Population by national or ethnic affiliation -
                Review for Republic of Montenegro and municipalities" (counts, pages 12-15, and %, pages 16-19)
  Popis03.zip   Book 3 "Religion, mother tongue and national or ethnic affiliation by age and sex - data by
                municipalities" (Montenegrin Cyrillic only, November 2004): table 1 "Population by religion" and
                table 2 "Population by mother tongue" (pages 8-11)

Each zip holds one PDF with a text layer. The zip is saved as published, the PDF is extracted next to it and converted
to text with `pdftotext -layout -enc UTF-8` (Xpdf 4; Git for Windows ships it in /mingw64/bin). Saved to
data/raw/crna_gora/monstat_census2003_timeline/ with a SOURCE.md (SHA-256 of every file).

Usage: .venv\\Scripts\\python.exe pipeline/download_monstat_montenegro_census2003_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.monstat.org/eng/page.php?id=184&page_id=184"
TERMS = "https://www.monstat.org/eng/page.php?id=2242&pageid=1"
BASE = "https://www.monstat.org/userfiles/file/popis03/"
OUT_DIR = schema.RAW_DIR / "crna_gora" / "monstat_census2003_timeline"
UA = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
BOOKS = {   # zip on the site: (PDF inside, title)
    "Popis01a.zip": ("Popis01a.pdf", 'Book 1 "Population - National or ethnic affiliation - Data by settlements and '
                                     'municipalities" (bilingual, Podgorica, September 2004)'),
    "Popis03.zip": ("knjiga3SVE.pdf", 'Book 3 "Population - Religion, mother tongue and national or ethnic affiliation '
                                      'by age and sex - Data by municipalities" (Montenegrin Cyrillic, Podgorica, '
                                      'November 2004)'),
}

SOURCE_MD = """# MONSTAT — Census of Population, Households and Dwellings 2003: ethnicity, religion, mother tongue (timeline)

- **Publisher**: Statistical Office of Montenegro (MONSTAT; in 2003 "Zavod za statistiku Republike Crne Gore").
- **Page**: {page} ("Population census 2003"; it links the publication `Popis01a.zip`, the other books of the series
  are in the same folder {base}).
- **Download date**: {date}
- **Licence**: MONSTAT terms of use ({terms}, read on {date}): statistical data and publications on the MONSTAT
  website "may be freely used, reproduced, adapted and further distributed by anyone", citing MONSTAT as the source
  (Article 51 of the Law on Official Statistics); unless otherwise stated the content is available under
  Creative Commons Attribution 4.0 International (CC BY 4.0). Cited as: Statistical Office of Montenegro (MONSTAT),
  Census of Population, Households and Dwellings 2003.
- **Reference date**: 31 October 2003 (census moment; permanent population); municipalities as of 1 January 2003 (21).
- **Tables used** (only the row "Republika Crna Gora" / "Република Црна Гора", as for the 2011 and 2023 censuses):
  - Book 1, "Stanovništvo prema nacionalnoj ili etničkoj pripadnosti - Pregled za Republiku Crnu Goru i opštine" /
    "Population by national or ethnic affiliation - Review for Republic of Montenegro and municipalities", parts 1-2
    (counts, pages 12-15; the % version, pages 16-19, is used as a check);
  - Book 3, table 1 "Становништво према вјероисповјести" (population by religion) and table 2 "Становништво према
    матерњем језику" (population by mother tongue), pages 8-11.
- **Files** (zip as published; PDF extracted from it; text = `pdftotext -layout -enc UTF-8`, {tool}):
{files}
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_monstat_montenegro_census2003_timeline.py`.
"""


def save(path: Path, content: bytes, lines: list[str], what: str) -> None:
    path.write_bytes(content)
    lines.append(f"  - `{path.name}` — {what} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
    print(path.name, len(content), "bytes")


def main() -> int:
    tool = shutil.which("pdftotext")
    if not tool:
        print("pdftotext not found (Xpdf/Poppler command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    version = subprocess.run([tool, "-v"], capture_output=True, text=True)
    tool_version = (version.stdout or version.stderr).splitlines()[0].strip()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for zname, (pdfname, title) in BOOKS.items():
        r = requests.get(BASE + zname, timeout=180, headers=UA)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{zname}: not a zip archive")
        save(OUT_DIR / zname, r.content, lines, f"{title}; {BASE}{zname}")
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            if z.namelist() != [pdfname]:
                raise ValueError(f"{zname}: unexpected content {z.namelist()}")
            pdf = z.read(pdfname)
        if not pdf.startswith(b"%PDF"):
            raise ValueError(f"{pdfname}: not a PDF")
        save(OUT_DIR / pdfname, pdf, lines, f"extracted from `{zname}`")
        txt = (OUT_DIR / pdfname).with_suffix(".txt")
        subprocess.run([tool, "-layout", "-enc", "UTF-8", str(OUT_DIR / pdfname), str(txt)], check=True)
        save(txt, txt.read_bytes(), lines, f"text of `{pdfname}`")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, base=BASE, terms=TERMS, date=dt.date.today().isoformat(), tool=tool_version,
                         files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
