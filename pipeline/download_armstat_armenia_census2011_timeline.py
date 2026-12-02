"""Download national tables of the 2011 Population Census of Armenia (Armstat), Armenian and English editions:
5.1 (ethnicity), 5.2-1 (ethnicity and mother tongue), 5.4 (ethnicity and religious belief), 6.2-1 (country of
citizenship) and 6.4 (birthplace by marz of permanent residence), for the timeline (QUESTIONS.md Q84).

Where the tables are: "The results of 2011 population census of RA" (https://www.armstat.am/am/?nid=532 and
/en/?nid=532) links one PDF per table under ../file/doc/<id>.pdf, recognised by the link text ("Աղյուսակ 5.1 ..." /
"Table 5.1 ..."; for 6.2 the first link, 6.2-1, is kept and its title checked by the transform). The marz
publications of 2011 (am/?nid=533..543) are not used: in several of them the PDF text has no column headers (Ararat
and Lori table 5.4, Tavush table 5.2-1), row labels are missing or digits run together, so their columns could not be
read without guessing; table 6.4 of the national publication gives the birthplace for every marz.
Each PDF is converted to text with `pdftotext -raw -enc UTF-8` (Xpdf/Poppler; Git for Windows ships it in
/mingw64/bin): the PDFs carry a correct ToUnicode map, so the Armenian labels come out as published. The rotated
column headers are read from the PDF itself by the transform (pipeline/pdf_text.py), with their positions.

Licence: Armstat states "By using the website, please refer to Statistical Committee RA. All rights reserved." -> no
open licence: shown citing Armstat; the PDFs and texts are NOT versioned (.gitignore); SHA-256 in SOURCE.md.

Saves to data/raw/armenia/armstat_census2011_timeline/: national_{hy,en}_<table>.pdf/.txt, SOURCE.md.

Usage: .venv\\Scripts\\python.exe pipeline/download_armstat_armenia_census2011_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.armstat.am"
OUT_DIR = schema.RAW_DIR / "armenia" / "armstat_census2011_timeline"
PAGES = {"national_hy": ("am", 532), "national_en": ("en", 532)}   # saved edition name: page (language, nid)
TABLES = ("5.1", "5.2-1", "5.4", "6.2", "6.4")
LINK = re.compile(r'href="\.\./file/doc/(\d+)\.pdf"[^>]*>(.*?)</a>', re.S)
TITLE = re.compile(r"(?:Աղյուսակ|Table)\s*(5\.1|5\.2-1|5\.4|6\.2|6\.4)(?:-1)?(?=\D)")

SOURCE_MD = """# Armstat — 2011 Population Census of the Republic of Armenia, national tables 5.1, 5.2-1, 5.4, 6.2-1, 6.4 (timeline)

- **Publisher**: Statistical Committee of the Republic of Armenia (Armstat).
- **Pages**: "The results of 2011 population census of RA" ({base}/am/?nid=532 Armenian edition,
  {base}/en/?nid=532 English edition); one PDF per table.
- **Tables**: 5.1 population by ethnicity, sex and age; 5.2-1 by ethnicity, sex and mother tongue; 5.4 by ethnicity,
  sex and religious belief; 6.2-1 by country of citizenship, residence status, sex and age; 6.4 by place of birth, sex
  and place of permanent residence (marz). De jure (permanent) population, Republic of Armenia.
- **Reference date**: 12 October 2011 (census moment).
- **Download date**: {date}
- **Licence**: no open licence ("By using the website, please refer to Statistical Committee RA. All rights
  reserved."): shown citing Armstat; **PDFs and their texts not versioned**; regenerate with
  `pipeline/download_armstat_armenia_census2011_timeline.py`. Permission to be asked in Phase 7.
- **Text**: `pdftotext -raw -enc UTF-8` ({tool}).
- **Files** (not versioned):
{files}
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_armstat_armenia_census2011_timeline.py`.
"""


def links(page: str) -> dict[str, str]:
    """{table: PDF id} from a listing page (first link of each table number)."""
    out: dict[str, str] = {}
    for pid, text in LINK.findall(page):
        m = TITLE.match(" ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split()))
        if m:
            out.setdefault(m.group(1), pid)
    if set(out) != set(TABLES):
        raise ValueError(f"tables found: {out}")
    return out


def main() -> int:
    tool = shutil.which("pdftotext")
    if not tool:
        print("pdftotext not found (Xpdf/Poppler command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    version = subprocess.run([tool, "-v"], capture_output=True, text=True)
    tool_version = (version.stdout or version.stderr).splitlines()[0].strip()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (globo-censos data pipeline)"
    lines = []
    for unit, (lang, nid) in PAGES.items():
        page_url = f"{BASE}/{lang}/?nid={nid}"
        r = s.get(page_url, timeout=120)
        r.raise_for_status()
        for table, pid in links(r.content.decode("utf-8", errors="replace")).items():
            url = f"{BASE}/file/doc/{pid}.pdf"
            r = s.get(url, timeout=300)
            r.raise_for_status()
            if not r.content.startswith(b"%PDF"):
                raise ValueError(f"{url} did not return a PDF")
            pdf = OUT_DIR / f"{unit}_{table}.pdf"
            pdf.write_bytes(r.content)
            subprocess.run([tool, "-raw", "-enc", "UTF-8", str(pdf), str(pdf.with_suffix(".txt"))], check=True)
            lines.append(f"  - `{pdf.name}` — table {table}, {page_url}: {url} ({len(r.content)} bytes, "
                         f"SHA-256 {hashlib.sha256(r.content).hexdigest()})")
            print(pdf.name, len(r.content), "bytes")
            time.sleep(0.5)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(base=BASE, date=dt.date.today().isoformat(), tool=tool_version,
                                                        files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
