"""Download the Croatian county population estimates workbook (DZS, no key) for the F2 population field.

Source page: https://podaci.dzs.hr/en/statistics/population/population-estimate/ ("Population estimate"), which
links the workbook "stanovnistvo-pregled-po-zupanijama.xlsx" (Population - overview by counties). Its sheet 7.4.4
"Population estimate, by age groups and sex, by counties, end of year" gives the total population of Croatia and
of its 21 counties at 31 December of each year (newest column = newest year). The link is read from the page each
time (the media folder changes with every edition). Saved as-is to data/raw/hrvatska/dzs_population/ with a
SOURCE.md; small (~250 KB) and versioned.

Usage:  .venv\\Scripts\\python.exe pipeline/download_dzs_population.py
pipeline/population_dzs_croatia.py reads it.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://podaci.dzs.hr/en/statistics/population/population-estimate/"
NAME = "stanovnistvo-pregled-po-zupanijama.xlsx"
OUT_DIR = schema.RAW_DIR / "hrvatska" / "dzs_population"
FILE = OUT_DIR / NAME

SOURCE_MD = """# DZS — Population estimate: overview by counties (Croatian Bureau of Statistics)

- **Publisher**: Državni zavod za statistiku (DZS, Croatian Bureau of Statistics).
- **URL**: {url}
  (linked from {page}, "Population estimate")
- **Download date**: {date}
- **Content used**: sheet 7.4.4 "Population estimate, by age groups and sex, by counties, end of year": total
  population (all ages, both sexes) of the Republic of Croatia and of its 21 counties (županije) at 31 December,
  newest year in the workbook. Footnote of the series: estimates from 2021 onwards are calculated on the basis of
  the 2021 Census.
- **Reference date**: 31 December of the newest year (see pipeline/population_dzs_croatia.py output).
- **Licence**: the workbook states "Users are kindly requested to state the source." Shown citing DZS.
- **File**: `{name}` — SHA-256 {sha}
"""


def main() -> int:
    page = requests.get(PAGE, timeout=120)
    page.raise_for_status()
    links = sorted(set(re.findall(r'(?:https?:)?//podaci\.dzs\.hr(/media/[\w-]+/' + re.escape(NAME) + ')',
                                  page.text)
                       + re.findall(r'href="(/media/[\w-]+/' + re.escape(NAME) + ')"', page.text)))
    if len(links) != 1:
        raise SystemExit(f"expected one link to {NAME} on {PAGE}, found {links}")
    url = "https://podaci.dzs.hr" + links[0]
    r = requests.get(url, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise SystemExit(f"{url}: not an xlsx file")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FILE.write_bytes(r.content)
    sha = hashlib.sha256(r.content).hexdigest()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(url=url, page=PAGE, date=dt.date.today().isoformat(), name=NAME, sha=sha),
        encoding="utf-8")
    print(f"{FILE.relative_to(schema.ROOT)}: {len(r.content)} bytes from {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
