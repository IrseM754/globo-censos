r"""Download Statbel's "Population par origine et pays de naissance, par commune" (Belgium), for the first step of the
timeline (QUESTIONS.md Q125: the last official figures up to 2000).

Statbel (Belgian statistical office), statistic "Diversité selon l'origine" (population register, 1 January): one
sheet per year from 2000 to the newest, each with Belgium, the regions, provinces, arrondissements and communes of
that year by origin group (Belgian of Belgian origin / Belgian of foreign origin / non-Belgian) and born in / outside
Belgium. The transform uses the sheet of 1 January 2000.

Usage:  .venv\Scripts\python.exe pipeline/download_statbel_origin2000_timeline.py
Writes data/raw/belgique/statbel_origin2000_timeline/Origine_par_commune.xlsx + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "belgique" / "statbel_origin2000_timeline"
PAGE = "https://statbel.fgov.be/fr/themes/population/structure-de-la-population/origine"
URL = ("https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.13%20Herkomst/"
       "Origine%20par%20commune.xlsx")
NAME = "Origine_par_commune.xlsx"
UA = {"User-Agent": "Mozilla/5.0 (data pipeline)"}

SOURCE_MD = """# Statbel (Belgium) — Population par origine et pays de naissance, par commune (timeline, 1 January 2000)

- **Publisher**: Statbel (Direction générale Statistique – Statistics Belgium), statistic «Diversité selon
  l'origine» (from the National Register).
- **Page**: {page}
- **File**: `{name}` — {url} ({size} bytes, SHA-256 {sha})
- **Download date**: {downloaded}
- **Licence**: Statbel publishes its statistics for free reuse with the source cited («Source: Statbel»); the exact
  licence text was not checked at download time, so the raw file is **not versioned** until it is confirmed
  (regenerate with `pipeline/download_statbel_origin2000_timeline.py`).
- **Content**: one sheet per 1 January from 2000 on: Belgium, regions, provinces, arrondissements and communes of
  that year, by origin group («Belge d'origine belge», «Belge ayant une origine étrangère» with its sub-groups,
  «Non-belge») and «Né en Belgique» / «Né hors Belgique».
- **Reference date used**: 1 January 2000 (sheet `2000`: the 589 communes of that date).
- **Use**: first step of the timeline (QUESTIONS.md Q125).
- **Reproduce**: `pipeline/download_statbel_origin2000_timeline.py`, then
  `pipeline/transform_statbel_origin2000_timeline.py`.
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers=UA, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise RuntimeError("not an xlsx workbook")
    (RAW / NAME).write_bytes(r.content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(page=PAGE, name=NAME, url=URL, size=len(r.content),
                                                    sha=hashlib.sha256(r.content).hexdigest(),
                                                    downloaded=dt.date.today().isoformat()), encoding="utf-8")
    print(NAME, len(r.content))
    return 0


if __name__ == "__main__":
    sys.exit(main())
