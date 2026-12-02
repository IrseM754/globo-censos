"""Download Croatia's 2001 census tables by county (Croatian Bureau of Statistics, DZS) for the timeline
(QUESTIONS.md Q84).

The 2001 census results are published as SAS HTML tables on DZS's former website (web.dzs.hr), in Croatian (Hrv)
and English (Eng). The main page of each "by towns/municipalities" table has the Republic of Croatia and the 21
counties:
  01_02_01  11. population by citizenship        01_02_03  13. population by mother tongue
  01_02_02  12. population by ethnicity          01_02_04  14. population by religion
and table 01_03_03 ("3. population by place of birth, sex and ethnicity, by counties") has one page for the Republic
(_RH) and one per county (_zupNN, listed on the table's index page). Both editions of the four main pages and of the
Republic page of 01_03_03 are saved (the transform keeps the Croatian labels and takes the English ones from DZS's
English edition); the county pages of 01_03_03 are saved in Croatian only (their row labels are the Republic's).

Usage:  .venv\\Scripts\\python.exe pipeline/download_dzs_croatia_census2001_timeline.py
Writes data/raw/hrvatska/dzs_census2001_timeline/*.html + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import re
import sys
import time
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "hrvatska" / "dzs_census2001_timeline"
BASE = "https://web.dzs.hr/{lang}/censuses/Census2001/Popis/{prefix}01_{table}/{page}"
MAIN_TABLES = ["02_01", "02_02", "02_03", "02_04"]
BIRTH_TABLE = "03_03"
EDITIONS = {"Hrv": "H", "Eng": "E"}   # language -> file prefix
UA = {"User-Agent": "globo-censos data pipeline"}

SOURCE_MD = """# DZS — Census of Population, Households and Dwellings 2001: citizenship, ethnicity, mother tongue, religion and
place of birth by county (Croatian Bureau of Statistics)

- **Pages**: tables of the 2001 census on DZS's former website, index
  https://web.dzs.hr/Hrv/censuses/Census2001/Popis/Hdefault.html (English:
  https://web.dzs.hr/Eng/censuses/Census2001/Popis/Edefault.html). URL pattern: {pattern}
  - `?01_02_01.html` … `?01_02_04.html`: tables 11–14 "Population by citizenship / ethnicity / mother tongue /
    religion, by towns/municipalities" — main page = Republic of Croatia + 21 counties (H = Croatian, E = English).
  - `H01_03_03_RH.html`, `H01_03_03_zupNN.html`: table 3 "Population by place of birth, sex and ethnicity, by
    counties" — one page for the Republic and one per county (Croatian), `E01_03_03_RH.html` (English, labels).
- **Download date**: {today}
- **Licence**: DZS asks users to state the source (as `../dzs_census2021/SOURCE.md`). Source: Croatian Bureau of
  Statistics (DZS), Census 2001.
- **Reference date**: 31 March 2001 (census moment).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_dzs_croatia_census2001_timeline.py`. Encoding of the pages: windows-1250.
- **Files** (SHA-256):
{files}
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=120, headers=UA)
            r.raise_for_status()
            if b"<TABLE" not in r.content.upper():
                raise ValueError(f"{url}: no table")
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10)
    raise AssertionError


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pages: list[tuple[str, str]] = []           # (file name, url)
    for lang, prefix in EDITIONS.items():
        for t in MAIN_TABLES:
            pages.append((f"{prefix}01_{t}.html", BASE.format(lang=lang, prefix=prefix, table=t,
                                                               page=f"{prefix}01_{t}.html")))
        pages.append((f"{prefix}01_{BIRTH_TABLE}_RH.html",
                      BASE.format(lang=lang, prefix=prefix, table=BIRTH_TABLE, page=f"{prefix}01_{BIRTH_TABLE}_RH.html")))
    index = get(BASE.format(lang="Hrv", prefix="H", table=BIRTH_TABLE, page=f"H01_{BIRTH_TABLE}.html")).decode("cp1250")
    counties = sorted(set(re.findall(rf'HREF="(H01_{BIRTH_TABLE}_zup\d\d\.html)"', index, re.I)))
    if len(counties) != 21:
        raise ValueError(f"{BIRTH_TABLE}: {len(counties)} county pages (expected 21)")
    pages += [(c, BASE.format(lang="Hrv", prefix="H", table=BIRTH_TABLE, page=c)) for c in counties]
    files = []
    for name, url in pages:
        content = get(url)
        (OUT / name).write_bytes(content)
        files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
        print(name, len(content), "bytes")
        time.sleep(0.3)
    pattern = BASE.format(lang="{Hrv|Eng}", prefix="{H|E}", table="{table}", page="{H|E}01_{table}[_RH|_zupNN].html")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(pattern=pattern, today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
