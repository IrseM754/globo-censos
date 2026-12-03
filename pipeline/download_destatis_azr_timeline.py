r"""Download older editions of the Destatis report on the Central Register of Foreigners (AZR), for the timeline
(QUESTIONS.md Q84): source `deutschland/destatis_azr_timeline`, the timeline of `deutschland/destatis_azr2025`.

The newest year (31 December 2025) comes from the statistical report "Ausländische Bevölkerung 2025"
(download_destatis_azr.py). Its predecessor series is Fachserie 1 Reihe 2 "Ausländische Bevölkerung - Ergebnisse
des Ausländerzentralregisters", one edition per reference date 31 December, archived as Excel workbooks in the
Statistische Bibliothek (the joint publication server of the statistical offices). The GENESIS-Online and
regionalstatistik.de web services answer "nicht berechtigt" (code 15) to the documented guest account for table
data (checked 2026-12-03), so the published workbooks are used.

Timeline steps: the register timelines of the project use 1 January of 2001/2006/2011/2016/2021; the AZR counts
at 31 December, so 31 Dec 2005/2010/2015/2020 (= 1 Jan 2006/2011/2016/2021) are taken, labelled with the year of
the reference date as in destatis_azr2025 (31 Dec 2025 -> 2025):

  2010200057005.xls                 Fachserie 1 R 2, 2005 (31.12.2005): table 10 (Länder x selected citizenships)
  2010200157005_korr03082016.xlsx   Fachserie 1 R 2, 2015 (31.12.2015, corrected edition of 3 Aug 2016):
                                    table 3 (Germany x selected citizenships 2008-2015, used for 31.12.2010: the
                                    2010 edition only exists as a PDF), table 10, table 18 (Länder,
                                    Regierungsbezirke, Kreise x the 5 most frequent citizenships), table 1 (totals)
  2010200207005_akt12042021.xlsx    Fachserie 1 R 2, 2020 (31.12.2020, updated edition of 12 Apr 2021): tables 1,
                                    3, 10 and 18 as above (values rounded to multiples of 5 from this edition on)

Two official code lists (no figures) give the ISO codes of the Kreis table their names and the English labels,
as in download_destatis_azr.py: the Destatis "Codeliste Staat" (XRepository) and the Eurostat CITIZEN code list.

Writes data/raw/deutschland/destatis_azr_timeline/ (the workbooks, staat_codelist.json, eurostat_citizen_en.tsv,
SOURCE.md with the SHA-256 of every file).

Usage:
  .venv\Scripts\python.exe pipeline/download_destatis_azr_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "deutschland" / "destatis_azr_timeline"
LIB = "https://www.statistischebibliothek.de/mir"
SERIES = f"{LIB}/receive/DESerie_mods_00000018"
# (file, derivate, record of the edition, reference date)
EDITIONS = [
    ("2010200057005.xls", "DEHeft_derivate_00001495", "DEHeft_mods_00004092", "31 December 2005"),
    ("2010200157005_korr03082016.xlsx", "DEHeft_derivate_00023453", "DEHeft_mods_00042099",
     "31 December 2015 (and 31 December 2010 from table 3)"),
    ("2010200207005_akt12042021.xlsx", "DEHeft_derivate_00060218", "DEHeft_mods_00134482", "31 December 2020"),
]
CODELIST_VERSION = "2026-08-05"
CODELIST_URL = ("https://www.xrepository.de/api/version_codeliste/"
                f"urn:de:bund:destatis:bevoelkerungsstatistik:schluessel:staat_{CODELIST_VERSION}/json")
CITIZEN_URL = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/codelist/ESTAT/CITIZEN/latest?format=TSV&lang=en"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# Destatis — Fachserie 1 Reihe 2 «Ausländische Bevölkerung – Ergebnisse des Ausländerzentralregisters», 2005, 2015, 2020

- **Publisher**: Statistisches Bundesamt (Destatis). Editions archived in the Statistische Bibliothek
  (series page: {series}).
- **Download date**: {downloaded}
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0,
  https://www.govdata.de/dl-de/by-2-0); the editions state «Vervielfältigung und Verbreitung, auch auszugsweise,
  mit Quellenangabe gestattet». Source: Statistisches Bundesamt (Destatis).
- **Reference dates**: 31 December 2005, 31 December 2010 (table 3 of the 2015 edition: the 2010 edition is only a
  PDF), 31 December 2015, 31 December 2020. Shown as years 2005/2010/2015/2020 (as `destatis_azr2025` shows
  31 December 2025 as 2025), i.e. the timeline steps 1 January 2006/2011/2016/2021.
- **31 December 2000** (first step of the timeline, QUESTIONS.md Q125): Germany only, from table 3 of the 2005
  edition (Germany 1998-2005). That table gives no figure for the citizenship of the former Yugoslavia / Serbia and
  Montenegro before 2004, so those persons are inside the residual of citizenships not shown separately. The
  editions before 2003 are scanned PDFs only (no Länder figures for 2000).
- **Population covered**: foreign residents only (persons without German citizenship registered in the
  Ausländerzentralregister); never subtracted from another source (QUESTIONS.md Q58).
- **Tables used**: table 10 (Länder x selected citizenships, with continent subtotals), table 3 (Germany, selected
  citizenships over 8 years), table 18 (Länder, Regierungsbezirke and Kreise on the territory of the reference
  date x the 5 most frequent citizenships, ISO alpha-2 codes; 2015 and 2020 editions), table 1 (totals 1871 onwards,
  only used by the tests). Kassel city + district and Cottbus + Spree-Neiße are published only together; the
  Saarland has no Kreis figures. The 2020 edition rounds every figure to a multiple of 5 («.» = secret).
- **Files** (SHA-256):
{files}
- **Code lists** (only to name the ISO codes of table 18 and for the English display names; no figures):
  - `staat_codelist.json`: Destatis «Codeliste Staat» version {codelist_version}, XRepository (KoSIT):
    {codelist_url}. Source: Statistisches Bundesamt (Destatis).
  - `eurostat_citizen_en.tsv`: Eurostat SDMX code list ESTAT/CITIZEN, English labels: {citizen_url}.
    Licence: Eurostat reuse policy (CC BY 4.0), © European Union.
- **Access note**: the GENESIS-Online and regionalstatistik.de REST services refuse table data to the guest account
  («nicht berechtigt», checked 2026-12-03), so the published workbooks are used.
- **Reproduce**: `pipeline/download_destatis_azr_timeline.py`, then `pipeline/transform_destatis_azr_timeline.py`.
"""


def get(url: str) -> bytes:
    r = requests.get(url, timeout=300, headers=HEADERS)
    r.raise_for_status()
    return r.content


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, derivate, record, ref in EDITIONS:
        url = f"{LIB}/servlets/MCRFileNodeServlet/{derivate}/{name}"
        data = get(url)
        if not (data.startswith(b"PK") or data.startswith(b"\xd0\xcf\x11\xe0")):
            raise SystemExit(f"{url} is not an Excel workbook")
        (RAW / name).write_bytes(data)
        lines.append(f"  - `{name}`: {url} (edition record {LIB}/receive/{record}; reference date {ref}; "
                     f"{len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()})")
        print(name, len(data), "bytes")
    codelist = get(CODELIST_URL)
    if not codelist.lstrip().startswith(b"{"):
        raise SystemExit("XRepository did not return JSON")
    (RAW / "staat_codelist.json").write_bytes(codelist)
    citizen = get(CITIZEN_URL)
    if b"\tSyria" not in citizen:
        raise SystemExit("Eurostat did not return the CITIZEN code list")
    (RAW / "eurostat_citizen_en.tsv").write_bytes(citizen)
    for name, data in (("staat_codelist.json", codelist), ("eurostat_citizen_en.tsv", citizen)):
        lines.append(f"  - `{name}`: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        series=SERIES, downloaded=dt.date.today().isoformat(), files="\n".join(lines),
        codelist_version=CODELIST_VERSION, codelist_url=CODELIST_URL, citizen_url=CITIZEN_URL), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
