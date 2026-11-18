"""Download the Croatian 2021 census workbook "Population by towns/municipalities" (DZS, no key).

Saved as-is to data/raw/hrvatska/dzs_census2021/ with a SOURCE.md. The workbook
(~18 MB) is not versioned (.gitignore); its SHA-256 is recorded in SOURCE.md.

Usage: python download_dzs_croatia.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

URL = "https://podaci.dzs.hr/media/td3jvrbu/popis_2021-stanovnistvo_po_gradovima_opcinama.xlsx"
PAGE = "https://podaci.dzs.hr/en/statistics/population/census/"
OUT_DIR = schema.RAW_DIR / "hrvatska" / "dzs_census2021"
FILE = OUT_DIR / "popis_2021-stanovnistvo_po_gradovima_opcinama.xlsx"

SOURCE_MD = """# DZS — Census of Population, Households and Dwellings 2021: population by towns/municipalities (Croatian Bureau of Statistics)

- **URL**: {url}
  (linked from {page})
- **Download date**: {date}
- **Licence**: the workbook states "Users are kindly requested to state the source"
  (Molimo korisnike da pri korištenju podataka navedu izvor). Source: Croatian Bureau of Statistics (DZS), Census 2021.
- **Reference year**: 2021 (census reference date 31 August 2021; final results published 22 September 2022).
- **Tables used** (sheets of the workbook; each has a Republic of Croatia row, one row per county and one per town/municipality):
  - `1.` Population by ethnicity (narodnost) -> variable `ethnicity`
  - `2.` Population by religion (vjera) -> variable `religion`
  - `3.` Population by citizenship (državljanstvo: Croatian / foreign / stateless / unknown) -> variable `citizenship`
  - `4.` Population by mother tongue (materinski jezik) -> variable `mother_tongue`
- **Labels**: bilingual as published (Croatian, then English); `category` keeps the Croatian label and
  `config/categories.yaml` takes the English label published by DZS.
- **Geography**: counties (županije, 20 + City of Zagreb) = NUTS 3 (NUTS2024 HR0xx); Republic = NUTS 0 (HR).
  Towns/municipalities (LAU) are in the file but not used yet (no LAU geometry).
- **File**: `popis_2021-stanovnistvo_po_gradovima_opcinama.xlsx` ({size} bytes, SHA-256 {sha}; not versioned,
  regenerate with `pipeline/download_dzs_croatia.py`). Transform: `pipeline/transform_dzs_croatia.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
    r.raise_for_status()
    FILE.write_bytes(r.content)
    sha = hashlib.sha256(r.content).hexdigest()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(url=URL, page=PAGE, date=dt.date.today().isoformat(),
                         size=len(r.content), sha=sha),
        encoding="utf-8")
    print(FILE, len(r.content), "bytes", sha)
    return 0


if __name__ == "__main__":
    sys.exit(main())
