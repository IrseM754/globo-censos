"""Download INSTAT's "Population on first January by prefecture and sex" workbook (Albania) for the F2 field.

Source page: https://www.instat.gov.al/en/themes/demography-and-social-indicators/population/ ("Population"),
which links the workbook "Popullsia më 1 janar sipas qarkut dhe gjinisë" (Population on first January by
prefecture and sex): total, male and female population of Albania and of its 12 prefectures (qarqe) at 1 January
of the last three years (estimates based on the 2023 Census). The link is read from the page each time (the
media folder changes with every edition).

Licence not clear (same as the INSTAT census tables, see data/raw/albania/instat_census2023/SOURCE.md): the raw
file is saved to data/raw/albania/instat_population/ with a SOURCE.md but **not versioned** (.gitignore);
regenerate it with this script.

Usage:  .venv\\Scripts\\python.exe pipeline/download_instat_population.py
pipeline/population_instat_albania.py reads it.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import re
import sys
from pathlib import Path
from urllib.parse import quote

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.instat.gov.al/en/themes/demography-and-social-indicators/population/"
LINK_RE = re.compile(r'href="(/media/[\w-]+/popullsia-m[^"/]*-1-janar-sipas-qarkut[^"/]*\.xlsx)"')
NAME = "population-1-january-by-prefecture-and-sex.xlsx"
OUT_DIR = schema.RAW_DIR / "albania" / "instat_population"
FILE = OUT_DIR / NAME
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos open data pipeline)"}

SOURCE_MD = """# INSTAT — Population on first January by prefecture and sex (Institute of Statistics, Albania)

- **Publisher**: INSTAT — Instituti i Statistikave (Institute of Statistics, Albania).
- **URL**: {url}
  (linked from {page}, "Population")
- **Download date**: {date}
- **Content used**: total population (column "Gjithsej/Total", both sexes) of Albania and of its 12 prefectures
  (qarqe) at 1 January of the newest year in the workbook. Note in the workbook: "Population estimates based on
  the 2023 Census."
- **Reference date**: 1 January of the newest year (see pipeline/population_instat_albania.py output).
- **Licence**: not clear (see data/raw/albania/instat_census2023/SOURCE.md: INSTAT says its statistics may be
  used and shared free of charge citing the source, but some publications require prior written permission).
  Shown citing "Source: INSTAT – Institute of Statistics"; **raw file not versioned** (regenerate with
  `pipeline/download_instat_population.py`); permission to be requested before launch (Phase 7).
- **Geography**: the 12 prefectures = NUTS 3 (NUTS2024 AL011–AL035).
- **File**: `{name}` (saved under this name) — SHA-256 {sha}
"""


def main() -> int:
    page = requests.get(PAGE, timeout=120, headers=HEADERS)
    page.raise_for_status()
    links = sorted(set(LINK_RE.findall(page.text)))
    if len(links) != 1:
        raise SystemExit(f"expected one prefecture workbook link on {PAGE}, found {links}")
    url = "https://www.instat.gov.al" + quote(html.unescape(links[0]))
    r = requests.get(url, timeout=300, headers=HEADERS)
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
