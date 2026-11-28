"""Download MONSTAT's "Population estimates and main demographic indicators" workbook (Montenegro) for F2.

Source page: https://www.monstat.org/eng/page.php?id=2000&pageid=48 (Demography -> Population estimations ->
Releases), which links one Excel workbook per year under
/uploads/files/demografija/osnovni demografski pokazatelji/<year>/. The newest year folder is used. Its sheet
"Tab 2" gives the total population of Montenegro at 1 January, mid-year and 31 December of that year.

Licence: no reuse licence stated (same as the 2023 Census tables, QUESTIONS.md Q14 = B): the raw file is saved to
data/raw/crna_gora/monstat_population/ with a SOURCE.md but **not versioned** (.gitignore); regenerate it with
this script.

Usage:  .venv\\Scripts\\python.exe pipeline/download_monstat_population.py
pipeline/population_monstat_montenegro.py reads it.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import re
import sys
from pathlib import Path
from urllib.parse import quote, unquote

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.monstat.org/eng/page.php?id=2000&pageid=48"
LINK_RE = re.compile(r'href="(/uploads/files/demografija/osnovni%20demografski%20pokazatelji/(\d{4})/[^"]+\.xlsx)"')
NAME = "population-estimates-and-main-demographic-indicators.xlsx"
OUT_DIR = schema.RAW_DIR / "crna_gora" / "monstat_population"
FILE = OUT_DIR / NAME
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos open data pipeline)"}

SOURCE_MD = """# MONSTAT — Population estimates and main demographic indicators (Statistical Office of Montenegro)

- **Publisher**: Uprava za statistiku Crne Gore (MONSTAT, Statistical Office of Montenegro).
- **URL**: {url}
  (linked from {page}, Demography → Population estimations → Releases; edition {year})
- **Download date**: {date}
- **Content used**: sheet "Tab 2" — "Population in Montenegro at beginning, middle, and end of {year}, by age
  groups": total population (row "Ukupno / Total", column "Ukupno / Total") at 31 December of the newest year.
- **Reference date**: 31 December {year}.
- **Licence**: no reuse licence is stated (site footer "All Rights Reserved by MONSTAT"; same situation as the
  2023 Census tables, QUESTIONS.md Q14 = B). Shown citing "Source: Statistical Office of Montenegro (MONSTAT)";
  **raw file not versioned** (regenerate with `pipeline/download_monstat_population.py`).
- **Geography**: Montenegro = one region at every NUTS level (ME, ME00, ME000).
- **File**: `{name}` (saved under this name) — SHA-256 {sha}
"""


def main() -> int:
    page = requests.get(PAGE, timeout=120, headers=HEADERS)
    page.raise_for_status()
    links = {}
    for path, year in LINK_RE.findall(html.unescape(page.text)):
        links.setdefault(int(year), set()).add(path)
    if not links:
        raise SystemExit(f"no population estimates workbook linked on {PAGE}")
    year = max(links)
    if len(links[year]) != 1:
        raise SystemExit(f"expected one workbook for {year} on {PAGE}, found {sorted(links[year])}")
    url = "https://www.monstat.org" + quote(unquote(next(iter(links[year]))))
    r = requests.get(url, timeout=300, headers=HEADERS)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise SystemExit(f"{url}: not an xlsx file")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FILE.write_bytes(r.content)
    sha = hashlib.sha256(r.content).hexdigest()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(url=url, page=PAGE, year=year, date=dt.date.today().isoformat(), name=NAME, sha=sha),
        encoding="utf-8")
    print(f"{FILE.relative_to(schema.ROOT)}: {len(r.content)} bytes from {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
