"""Download Austria's population by citizenship and by country of birth on 1 January (Statistik Austria), newest year.

Newest official figures for Austria (QUESTIONS.md Q58): the population register statistics (Statistik des
Bevölkerungsstandes, based on the Central Register of Residents ZMR) as published by Statistik Austria in the
workbook "Bevölkerung am 01.01.<year> nach Staatsangehörigkeit, Geburtsland sowie Geschlecht und administrativen
Gebietseinheiten" (sheets "Staatsangehörigkeit" and "Geburtsland": Austria, NUTS 1, NUTS 2, NUTS 3, political
districts and every municipality, in groups of countries with selected single countries).

The newest year is found on the publisher's page (the link to Bev_Staatsangeh_Geburtsland_Gebietseinheiten_<year>.ods).

Usage:  .venv\\Scripts\\python.exe pipeline/download_statistik_austria.py
Writes data/raw/osterreich/statistik_austria_bevstand/<file>.ods + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import re
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "osterreich" / "statistik_austria_bevstand"
SITE = "https://www.statistik.at"
PAGE = (SITE + "/statistiken/bevoelkerung-und-soziales/bevoelkerung/bevoelkerungsstand/"
        "bevoelkerung-nach-staatsangehoerigkeit/-geburtsland")
FILE_RE = re.compile(r'href="(/fileadmin/[^"]*/Bev_Staatsangeh_Geburtsland_Gebietseinheiten_(\d{4})\.ods)"')
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# Statistik Austria — population by citizenship and by country of birth, 1 January {year}

- **Publisher**: Bundesanstalt Statistik Österreich (STATISTIK AUSTRIA), Statistik des Bevölkerungsstandes
  (population register statistics based on the Central Register of Residents, ZMR).
- **Page**: {page}
- **File**: {url}
  "Bevölkerung am 01.01.{year} nach Staatsangehörigkeit, Geburtsland sowie Geschlecht und administrativen
  Gebietseinheiten" — sheets "Staatsangehörigkeit" (citizenship) and "Geburtsland" (country of birth): Austria,
  NUTS 1, NUTS 2, NUTS 3, political districts / Vienna districts and every municipality (LAU), in groups of countries
  with selected single countries ("darunter"), both sexes.
- **Download date**: {today}
- **Reference date**: 1 January {year} (population with main residence in Austria).
- **Licence**: © STATISTIK AUSTRIA. Reproduction, distribution and making available for commercial and
  non-commercial purposes is allowed with the source "STATISTIK AUSTRIA" and correct reproduction; processed or
  partial use must say that the content was processed (imprint:
  https://www.statistik.at/ueber-uns/aufgaben-und-grundsaetze/rechtsgrundlagen/impressum). This project processes
  the tables (see pipeline/transform_statistik_austria.py).
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    page = requests.get(PAGE, headers=HEADERS, timeout=120)
    page.raise_for_status()
    found = sorted({(int(y), p) for p, y in FILE_RE.findall(page.text)})
    if not found:
        raise RuntimeError(f"no Bev_Staatsangeh_Geburtsland_Gebietseinheiten_<year>.ods link on {PAGE}")
    year, path = found[-1]
    url = SITE + path
    r = requests.get(url, headers=HEADERS, timeout=300)
    r.raise_for_status()
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / Path(path).name
    target.write_bytes(r.content)
    files = f"  - `{target.name}` — {hashlib.sha256(r.content).hexdigest()}"
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(year=year, page=PAGE, url=url, today=date.today().isoformat(),
                                                    files=files), encoding="utf-8")
    print(f"{target.name}: {len(r.content)} bytes (reference 1 Jan {year})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
