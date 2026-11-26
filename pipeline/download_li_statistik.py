"""Download Liechtenstein's population statistics on 31 December (Amt für Statistik, Bevölkerungsstand tables).

Newest official figures for Liechtenstein (QUESTIONS.md Q58): the yearly "Bevölkerungsstand 31. Dezember" workbook
of the Office of Statistics (Amt für Statistik Liechtenstein), from the population register, licence CC BY 4.0.
Table 2.1.5 gives the permanent resident population (ständige Bevölkerung) by every citizenship, sex and municipality
of residence (the 11 Gemeinden). The workbook link carries the year, so the release page is searched for it.

Usage:  .venv\\Scripts\\python.exe pipeline/download_li_statistik.py
Writes data/raw/liechtenstein/statistik_bevoelkerungsstand/<workbook>.xlsx + SOURCE.md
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

RAW = schema.RAW_DIR / "liechtenstein" / "statistik_bevoelkerungsstand"
BASE = "https://www.statistikportal.li"
PAGE = BASE + "/de/themen/bevoelkerung/bevoelkerungsstand"
# Final December tables ("...-YYYYdez-tabellen.xlsx"), not the provisional ones ("vorlaeufige-dezember").
LINK = re.compile(r'href="(/statistikportal/publications/211-bevoelkerungsstand/[^"]+_bevoelkerungsstand-(\d{4})dez-tabellen\.xlsx)"')
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# Amt für Statistik Liechtenstein — Bevölkerungsstand 31. Dezember {year} (tables)

- **URL**: {url} (linked from {page})
- **Publisher**: Amt für Statistik Liechtenstein (Office of Statistics), yearly publication 211 "Bevölkerungsstand";
  sheet "Metadaten" gives the publication date and the terms of use.
- **Download date**: {today}
- **Licence**: CC BY 4.0 (sheet "Metadaten", "Nutzungsbedingungen"); source: Amt für Statistik Liechtenstein.
- **Reference date**: 31 December {year} (population register).
- **Content used**: table 2.1.5 "Ständige Bevölkerung nach Staatsbürgerschaft, Geschlecht und Wohngemeinde":
  permanent resident population by every citizenship (grouped as Liechtenstein, Switzerland, EEA, other Europe,
  Africa, America, Asia, Oceania) and sex, Liechtenstein and its 11 municipalities.
- **File**: `{name}` ({size} bytes, SHA-256 {sha}).
- **Reproduce**: `pipeline/download_li_statistik.py` + `pipeline/transform_li_statistik.py`.
"""


def main() -> int:
    page = requests.get(PAGE, timeout=120, headers=HEADERS)
    page.raise_for_status()
    links = sorted({(int(y), href) for href, y in LINK.findall(page.text)})
    if not links:
        raise RuntimeError(f"no December tables linked from {PAGE}")
    year, href = links[-1]
    r = requests.get(BASE + href, timeout=300, headers=HEADERS)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise ValueError("the download is not an xlsx workbook")
    RAW.mkdir(parents=True, exist_ok=True)
    name = href.rsplit("/", 1)[1]
    for old in RAW.glob("*.xlsx"):
        if old.name != name:
            old.unlink()
    (RAW / name).write_bytes(r.content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, url=BASE + href, page=PAGE, today=date.today().isoformat(), name=name, size=len(r.content),
        sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    print(RAW / name, len(r.content), "bytes; year", year)
    return 0


if __name__ == "__main__":
    sys.exit(main())
