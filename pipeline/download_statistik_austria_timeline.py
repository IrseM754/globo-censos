r"""Download older years of Austria's population by citizenship and by country of birth (31 October), by Bundesland
(Statistik Austria), for the timeline (QUESTIONS.md Q84).

The newest year (download_statistik_austria.py) comes from a workbook by municipality that exists for the newest year
only. For the older years Statistik Austria publishes two time-series workbooks by Bundesland (= NUTS 2, unchanged
since 1995), one sheet per year since 2011, with detailed countries inside groups:
  Bev_Staatb_Geschl_Bundesl_seit_2011.ods    population by detailed citizenship, sex and Bundesland
  Bev_Gebland_Geschl_Bundesl_seit_2011.ods   population by detailed country of birth, sex and Bundesland
Also saved: the German and English labels of Eurostat's CITIZEN and C_BIRTH code lists (from migr_pop1ctz /
migr_pop3ctb, Austria, 2021), used by the transform to give each published German country name its English name.

Licence CC BY 4.0 (as for the newest year): raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_statistik_austria_timeline.py
Writes data/raw/osterreich/statistik_austria_bevstand_timeline/*.ods, eurostat_<dataset>_<lang>.json, SOURCE.md.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_statistik_austria as base  # noqa: E402

OUT = schema.RAW_DIR / "osterreich" / "statistik_austria_bevstand_timeline"
FILES = ["Bev_Staatb_Geschl_Bundesl_seit_2011.ods", "Bev_Gebland_Geschl_Bundesl_seit_2011.ods"]
FILE_URL = base.SITE + "/fileadmin/pages/407/{name}"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"

SOURCE_MD = """# Statistik Austria — population by detailed citizenship / country of birth, sex and Bundesland, since 2011

- **Page**: {page}
- **Files**: `Bev_Staatb_Geschl_Bundesl_seit_2011.ods` («Bevölkerung nach detaillierter Staatsangehörigkeit,
  Geschlecht und Bundesland») and `Bev_Gebland_Geschl_Bundesl_seit_2011.ods` («… nach detailliertem Geburtsland …»),
  {file_url}; one sheet per year (register-based counts on 31 October: Registerzählung 2011 and 2021, annual
  register-based statistics in the other years), Austria and the nine Bundesländer, groups of countries with detailed countries inside.
- **Country names**: Eurostat code lists CITIZEN and C_BIRTH in German and English, as returned with
  {eurostat} (`geo=AT`, `time=2021`, `lang=DE|EN`, age total, sex total, unit number).
- **Download date**: {today}
- **Licence**: Statistik Austria, CC BY 4.0 (as `../statistik_austria_bevstand/SOURCE.md`); Eurostat, free reuse with
  attribution (Commission Decision 2011/833/EU). Raw files versioned.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files** (SHA-256):
{files}
"""


def save(name: str, content: bytes, files: list[str]) -> None:
    (OUT / name).write_bytes(content)
    files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
    print(name, len(content), "bytes")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files: list[str] = []
    for name in FILES:
        r = requests.get(FILE_URL.format(name=name), headers=base.HEADERS, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{name}: not an ODS workbook")
        save(name, r.content, files)
    for dataset in ("migr_pop1ctz", "migr_pop3ctb"):
        for lang in ("DE", "EN"):
            r = requests.get(EUROSTAT.format(dataset=dataset), timeout=300,
                             params={"format": "JSON", "lang": lang, "geo": "AT", "time": "2021", "age": "TOTAL",
                                     "sex": "T", "unit": "NR"}, headers={"User-Agent": "census-globe-pipeline"})
            r.raise_for_status()
            save(f"eurostat_{dataset}_{lang.lower()}.json", r.content, files)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(page=base.PAGE, file_url=FILE_URL.format(name="<file>"),
                                                    eurostat=EUROSTAT.format(dataset="<dataset>"),
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
