r"""Download the Destatis statistical report "Ausländische Bevölkerung 2025" (Central Register of Foreigners).

Phase 0c (QUESTIONS.md Q58): Germany's newest official figures on citizenship are the foreign residents
registered in the Ausländerzentralregister (AZR) on 31 December 2025. The register only counts foreign
residents ("foreign residents only": never subtracted from another source). GENESIS-Online needs an
account for its API, so the public statistical report (one workbook with machine-readable "csv-" sheets)
is used instead:

  csv-12521-10  Germany: every citizenship (Destatis country keys), 31.12.2025
  csv-12521-08  Länder x selected citizenships, 31.12.2025
  csv-12521-13  Kreise / kreisfreie Städte x the 5 most frequent citizenships + total, 31.12.2025
                (a few Kreise are published only together: Kassel city + district, the whole Saarland,
                Cottbus + Spree-Neiße; the whole Saarland)

The Kreis table identifies citizenships by ISO 3166-1 alpha-2 codes, the Germany table by Destatis country
keys. Two official code lists are downloaded to join them and to give the English names:

  staat_codelist.json   Destatis "Codeliste Staat" (Staats- und Gebietssystematik) from XRepository:
                        Destatis key <-> ISO alpha-2
  eurostat_citizen_en.tsv  Eurostat SDMX code list CITIZEN, English labels by (Eurostat) country code

This script only downloads the workbook and writes its SOURCE.md; the transform into the common long
format is a separate step (see PROGRESS.md, Phase 0c, Germany).

Writes:
  data/raw/deutschland/destatis_azr2025/statistischer-bericht-auslaend-bevoelkerung-2010200257005.xlsx,
  staat_codelist.json, eurostat_citizen_en.tsv (+ SOURCE.md)

Usage:
  .venv\Scripts\python.exe pipeline/download_destatis_azr.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

FILE = "statistischer-bericht-auslaend-bevoelkerung-2010200257005.xlsx"
URL = ("https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Migration-Integration/Publikationen/"
       f"Downloads-Migration/{FILE}?__blob=publicationFile")
PAGE = "https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Migration-Integration/_inhalt.html"
RAW = schema.RAW_DIR / "deutschland" / "destatis_azr2025"
CODELIST_VERSION = "2026-08-05"
CODELIST_URL = ("https://www.xrepository.de/api/version_codeliste/"
                f"urn:de:bund:destatis:bevoelkerungsstatistik:schluessel:staat_{CODELIST_VERSION}/json")
CITIZEN_URL = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/codelist/ESTAT/CITIZEN/latest?format=TSV&lang=en"
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# Destatis — Statistischer Bericht «Ausländische Bevölkerung 2025» (Ausländerzentralregister)

- **URL**: {url} (listed on {page})
- **Download date**: {downloaded}
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0); source: Statistisches
  Bundesamt (Destatis), 2026.
- **Reference date**: 31 December 2025 (foreign population registered in the Central Register of Foreigners).
- **Population covered**: foreign residents only (persons without German citizenship); never subtracted from
  another source (QUESTIONS.md Q58). Report series 12521 (Ausländerstatistik).
- **Tables used**: csv-12521-10 (Germany, every citizenship), csv-12521-08 (Länder, selected citizenships),
  csv-12521-13 (Kreise and NUTS 2 regions, 5 most frequent citizenships and total), plus the layout sheet
  12521-10 for the German names with umlauts. Some Kreise are only published together (Kassel city + district,
  Cottbus + Spree-Neiße, the whole Saarland).
- **File**: `{file}` ({size} bytes, SHA-256 {sha}).
- **Code lists** (only to join the Kreis table's ISO alpha-2 codes to the Destatis country keys of the Germany
  table, and for the English display names; no figures):
  - `staat_codelist.json`: Destatis «Codeliste Staat» version {codelist_version} (Staats- und
    Gebietssystematik, Statistisches Bundesamt), published on XRepository (KoSIT): {codelist_url}
    ({codelist_size} bytes). Source: Statistisches Bundesamt (Destatis).
  - `eurostat_citizen_en.tsv`: Eurostat SDMX code list ESTAT/CITIZEN, English labels: {citizen_url}
    ({citizen_size} bytes). Licence: Eurostat reuse policy (CC BY 4.0), © European Union.
- **Reproduce**: `pipeline/download_destatis_azr.py`.
"""


def main() -> int:
    r = requests.get(URL, timeout=300, headers=HEADERS)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise SystemExit("Destatis did not return an xlsx workbook")
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / FILE).write_bytes(r.content)
    codelist = requests.get(CODELIST_URL, timeout=120, headers=HEADERS)
    codelist.raise_for_status()
    codelist.json()   # must be JSON
    (RAW / "staat_codelist.json").write_bytes(codelist.content)
    citizen = requests.get(CITIZEN_URL, timeout=120, headers=HEADERS)
    citizen.raise_for_status()
    if "\tSyria" not in citizen.text:
        raise SystemExit("Eurostat did not return the CITIZEN code list")
    (RAW / "eurostat_citizen_en.tsv").write_bytes(citizen.content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        url=URL, page=PAGE, downloaded=dt.date.today().isoformat(), file=FILE, size=len(r.content),
        sha=hashlib.sha256(r.content).hexdigest(), codelist_version=CODELIST_VERSION, codelist_url=CODELIST_URL,
        codelist_size=len(codelist.content), citizen_url=CITIZEN_URL, citizen_size=len(citizen.content)),
        encoding="utf-8")
    print(f"{(RAW / FILE).relative_to(schema.ROOT)}: {len(r.content)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
