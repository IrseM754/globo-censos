"""Download Croatia's 2011 census tables by county (Croatian Bureau of Statistics, DZS) for the timeline
(QUESTIONS.md Q84).

The 2011 census results are published as HTML tables on DZS's former website (web.dzs.hr), in Croatian (Hrv) and
English (Eng); the page "<table>_RH.html" of each table has the Republic of Croatia and the 21 counties:
  01_01_04  population by ethnicity          01_01_10  population by religion
  01_01_06  population by citizenship        01_01_08  population by mother tongue
the same four tables as the 2021 workbook (download_dzs_croatia.py). Both editions are saved: the transform keeps
the Croatian labels (as for 2021) and takes the English ones from DZS's English edition.

Usage:  .venv\\Scripts\\python.exe pipeline/download_dzs_croatia_census2011_timeline.py
Writes data/raw/hrvatska/dzs_census2011_timeline/{h,e}<table>_RH.html + SOURCE.md (versioned: small).
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "hrvatska" / "dzs_census2011_timeline"
BASE = "https://web.dzs.hr/{lang}/censuses/census2011/results/htm/{folder}/{page}"
TABLES = ["01_01_04", "01_01_10", "01_01_06", "01_01_08"]
EDITIONS = {"Hrv": ("H", "h"), "Eng": ("e", "e")}   # language -> (folder prefix, page prefix)
# table 16 "Population by place of birth and sex": its first page holds the Republic and the 21 counties (the
# towns and municipalities are on one page per county, not used); saved with the same file-name pattern
BIRTH = "01_01_25"
BIRTH_PAGES = {"Hrv": ("H01_01_25/H01_01_25.html", "h01_01_25_RH.html"),
               "Eng": ("e01_01_25/E01_01_25.html", "e01_01_25_RH.html")}

SOURCE_MD = """# DZS — Census of Population, Households and Dwellings 2011: ethnicity, religion, citizenship, mother tongue
and place of birth by county (Croatian Bureau of Statistics)

- **Pages**: {pages}
  (tables "… by towns/municipalities, 2011 census", page of the Republic of Croatia and its counties; listed on
  https://web.dzs.hr/Hrv/censuses/census2011/results/censustabshtm.htm and its English counterpart).
- **Download date**: {today}
- **Licence**: DZS asks users to state the source (as `../dzs_census2021/SOURCE.md`). Source: Croatian Bureau of
  Statistics (DZS), Census 2011.
- **Reference date**: 31 March 2011.
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Encoding of the pages: windows-1250.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files, pages = [], []
    for lang, (folder, page) in EDITIONS.items():
        targets = [(BASE.format(lang=lang, folder=f"{folder}{t}", page=f"{page}{t}_RH.html"), f"{page}{t}_RH.html")
                   for t in TABLES]
        targets.append((BASE.format(lang=lang, folder=BIRTH_PAGES[lang][0].split("/")[0],
                                    page=BIRTH_PAGES[lang][0].split("/")[1]), BIRTH_PAGES[lang][1]))
        for url, name in targets:
            r = requests.get(url, timeout=120)
            r.raise_for_status()
            if b"<table" not in r.content:
                raise ValueError(f"{url}: no table")
            (OUT / name).write_bytes(r.content)
            files.append(f"  - `{name}` ({len(r.content)} bytes) — {hashlib.sha256(r.content).hexdigest()}")
            pages.append(url)
            print(name, len(r.content), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(pages=", ".join(pages), today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
