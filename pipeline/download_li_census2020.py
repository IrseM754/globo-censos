"""Download Liechtenstein's Population Census 2020 tables (Volkszählung 2020, Bevölkerungsstruktur) from the Office of
Statistics (Amt für Statistik Liechtenstein).

Newest official figures on religion and language in Liechtenstein (QUESTIONS.md Q58, Q81): the 2020 census
(reference date 31 December 2020; the 2025 census results are not published yet). One workbook, linked from the
publication "Bevölkerungsstruktur 2020" (https://www.statistikportal.li/de/publikation/bevoelkerungsstruktur-2020/
2020/01/v-1/p11876/pdf, section 12 "Daten / Karten", link "[xlsx] Bevölkerungsstruktur 2020 Tabellen"). Used sheets:
  1.108  Ständige Bevölkerung nach Religion, Heimat und Wohngemeinde
  1.111  Ständige Bevölkerung nach Hauptsprache und Wohngemeinde
  1.115  Ständige Bevölkerung nach Sprache zu Hause, Geschlecht und Wohngemeinde

Usage:  .venv\\Scripts\\python.exe pipeline/download_li_census2020.py
Writes data/raw/liechtenstein/statistik_census2020/<file>.xlsx + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "liechtenstein" / "statistik_census2020"
URL = ("https://www.statistikportal.li/statistikportal/publications/213-bevoelkerungsstruktur/2020/01/1/"
       "213.2020.01.1_02_bevoelkerungsstruktur-2020-tabellen.xlsx")
HEADERS = {"User-Agent": "globo-censos-pipeline/1.0"}

SOURCE_MD = """# Amt für Statistik Liechtenstein — Volkszählung 2020: Bevölkerungsstruktur 2020, Tabellen

- **Publisher**: Amt für Statistik Liechtenstein (Office of Statistics of the Principality of Liechtenstein).
- **URL**: {url}
  (linked from the publication "Bevölkerungsstruktur 2020", 15 Dec 2022, publication ID 213.2020.01.1:
  https://www.statistikportal.li/de/publikation/bevoelkerungsstruktur-2020/2020/01/v-1/p11876/pdf)
- **Sheets used**: 1.108 (permanent resident population by religion and municipality of residence), 1.111 (by main
  language — "Hauptsprache", the language one thinks in and knows best — and municipality), 1.115 (by language
  spoken at home and municipality). Only the first block of each sheet (whole population) is used.
- **Download date**: {today}
- **Reference date**: 31 December 2020 (Population Census 2020, permanent resident population, 39 055 persons).
- **Licence**: CC BY 4.0 (sheet "Metadaten", "Nutzungsbedingungen"); source: Amt für Statistik Liechtenstein.
- **Files** (SHA-256):
  - `{name}` — {sha}
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers=HEADERS, timeout=300)
    r.raise_for_status()
    name = URL.rsplit("/", 1)[1]
    (OUT / name).write_bytes(r.content)
    print(name, len(r.content), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(url=URL, today=date.today().isoformat(), name=name,
                                                    sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
