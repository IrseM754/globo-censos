"""Download Germany's Zensus 2022 population by religious affiliation for every municipality (Destatis).

Newest official religion figures for Germany (QUESTIONS.md Q58): the census of 15 May 2022 published, as a special
evaluation ("Sonderauswertung") of the statistical offices of the Federation and the Länder, the population of every
municipality (Gemeinde) by membership of the public-law Roman Catholic Church, the public-law Protestant (EKD)
Church, and the rest ("Sonstige, keine, ohne Angabe"). Public workbook, no account needed (the Zensus database API
itself requires a registered account).

Usage:  .venv\\Scripts\\python.exe pipeline/download_destatis_zensus_religion.py
Writes  data/raw/deutschland/destatis_zensus2022_religion/<workbook>.xlsx + SOURCE.md
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "deutschland" / "destatis_zensus2022_religion"
WORKBOOK = "bevoelkerung_religionszugehoerigkeit_je_gemeinde.xlsx"
PAGE = "https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Zensus2022/_inhalt.html"
URL = ("https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Zensus2022/Publikationen/"
       f"Downloads-Publikationen/Sonderauswertungen/{WORKBOOK}?__blob=publicationFile")
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# Destatis — Zensus 2022: Bevölkerung nach Religionszugehörigkeit, Anteil je Gemeinde (Sonderauswertung)

- **URL**: {url} (listed on {page}, "Sonderauswertungen")
- **Publisher**: Statistische Ämter des Bundes und der Länder, represented by the Statistisches Bundesamt (Destatis);
  published 4 July 2024.
- **Download date**: {today}
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0); source: Statistische Ämter des
  Bundes und der Länder, Zensus 2022.
- **Reference date**: 15 May 2022 (Zensus 2022).
- **Content**: sheet "Religion": Germany and every municipality (12-digit regional key, 10,786 Gemeinden) with the
  population and its membership of the Roman Catholic Church (public-law), the Protestant Church (public-law) and
  "Sonstige, keine, ohne Angabe" (other, none, not stated), absolute and in %. Figures are perturbed for statistical
  confidentiality (sums may differ slightly); "( )" marks shares of limited reliability.
- **File**: `{workbook}` ({size} bytes, SHA-256 {sha}).
- **Reproduce**: `pipeline/download_destatis_zensus_religion.py`.
"""


def main() -> int:
    r = requests.get(URL, timeout=300, headers=HEADERS)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise ValueError("the download is not an xlsx workbook")
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / WORKBOOK).write_bytes(r.content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        url=URL, page=PAGE, today=date.today().isoformat(), workbook=WORKBOOK, size=len(r.content),
        sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    print(RAW / WORKBOOK, len(r.content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
