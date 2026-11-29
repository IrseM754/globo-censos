"""Download Eurostat's official list of changes between NUTS 2021 and NUTS 2024 (QUESTIONS.md Q59 = A).

nuts_same_boundary.py uses it to decide which NUTS 2021 regions are the same territory as the NUTS 2024 region with
the same code, so the NUTS 2024 total population can be shown on them: comparing the GISCO 1:1 million polygons
alone cannot tell a boundary change from a different generalisation of the same line.

Usage:  .venv\\Scripts\\python.exe pipeline/download_eurostat_nuts_changes.py
Writes data/raw/europa/eurostat_nuts_changes/NUTS2021-NUTS2024.xlsx + SOURCE.md
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://ec.europa.eu/eurostat/web/nuts/history"
URL = ("https://ec.europa.eu/eurostat/documents/345175/629341/NUTS2021-NUTS2024.xlsx/"
       "2b35915f-9c14-6841-8197-353408c4522d?t=1717505289640")
OUT_DIR = schema.RAW_DIR / "europa" / "eurostat_nuts_changes"
FILE = "NUTS2021-NUTS2024.xlsx"

SOURCE_MD = """# Eurostat — NUTS history: list of changes NUTS 2021 - NUTS 2024

- **URL**: {url}
- **Found on**: {page} (link «NUTS 2021 - NUTS 2024»)
- **Download date**: {today}
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference**: NUTS 2024 classification (Commission Delegated Regulation (EU) 2023/674), in force from 1 January
  2024, compared with NUTS 2021.
- **Use**: codes of the NUTS 2021 regions whose territory or code changed in NUTS 2024; the other NUTS 2021 regions
  are the same territory as the NUTS 2024 region with the same code (pipeline/nuts_same_boundary.py, QUESTIONS.md
  Q59 = A). Not a data source of the map modes.
- **Files** (SHA-256):
  - `{file}` — {sha} ({size} bytes)
- **Reproduce**: `pipeline/download_eurostat_nuts_changes.py`.
"""


def main() -> int:
    r = requests.get(URL, timeout=120, headers={"User-Agent": "globo-censos data pipeline"})
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise SystemExit(f"not an xlsx file ({r.headers.get('content-type')})")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / FILE).write_bytes(r.content)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        url=URL, page=PAGE, today=date.today().isoformat(), file=FILE,
        sha=hashlib.sha256(r.content).hexdigest(), size=len(r.content)), encoding="utf-8")
    print(OUT_DIR / FILE, len(r.content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
