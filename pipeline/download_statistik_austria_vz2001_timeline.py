r"""Download the Austrian census 2001 (Volkszählung 2001, Statistik Austria) tables of the "historical censuses"
page, for the timeline (QUESTIONS.md Q84).

  Religion.ods        A1  population by religion and Bundesland, censuses 1951-2001 (2001 block used)
                      A2  population 2001 by detailed religion and citizenship (Austria)
  Umgangssprache.ods  A1  Austrian citizens by colloquial language and Bundesland, since 1971
                      A2  population 2001 by colloquial language, citizenship and country of birth (Austria)
  Bevoelkerung.ods    STAATB  population by citizenship, censuses 1951-2021 (Austria)
Statistik Austria publishes no 2001 table of the whole population by colloquial language, citizenship or country of
birth by Bundesland on this page (only the Austrian citizens by colloquial language).

Licence CC BY 4.0 (as the other Statistik Austria sources): raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_statistik_austria_vz2001_timeline.py
Writes data/raw/osterreich/statistik_austria_vz2001_timeline/*.ods + SOURCE.md.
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

OUT = schema.RAW_DIR / "osterreich" / "statistik_austria_vz2001_timeline"
PAGE = base.SITE + "/statistiken/bevoelkerung-und-soziales/bevoelkerung/bevoelkerungsstand/historische-volkszaehlungen"
FILES = ["Religion.ods", "Umgangssprache.ods", "Bevoelkerung.ods"]
FILE_URL = base.SITE + "/fileadmin/pages/402/{name}"

SOURCE_MD = """# Statistik Austria — Volkszählung 2001 (census of 15 May 2001), tables of the historical censuses page

- **Page**: {page}
- **Files**: {file_url}
  - `Religion.ods`: A1 «Bevölkerung nach dem Religionsbekenntnis und Bundesländern 1951 bis 2001»; A2
    «Bevölkerung 2001 nach Religionsbekenntnis und Staatsangehörigkeit».
  - `Umgangssprache.ods`: A1 «Bevölkerung mit österreichischer Staatsbürgerschaft nach Umgangssprache seit 1971»;
    A2 «Bevölkerung 2001 nach Umgangssprache, Staatsangehörigkeit und Geburtsland».
  - `Bevoelkerung.ods`: STAATB «Bevölkerung nach Staatsangehörigkeit und Geschlecht 1951 bis 2021».
- **Download date**: {today}
- **Licence**: Statistik Austria, CC BY 4.0 (as `../statistik_austria_bevstand/SOURCE.md`). Source to cite:
  STATISTIK AUSTRIA, Volkszählung 2001. Raw files versioned.
- **Reference date**: census day 15 May 2001 (resident population, Hauptwohnsitz).
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Census of 15 May 1991** (first step of the timeline, QUESTIONS.md Q125): the 1991 block of `Religion.ods` A1
  (Austria and Bundesländer) and the 1991 column of `Bevoelkerung.ods` STAATB (Austria) are used too.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for name in FILES:
        r = requests.get(FILE_URL.format(name=name), headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{name}: not an ODS file")
        (OUT / name).write_bytes(r.content)
        files.append(f"  - `{name}` ({len(r.content)} bytes) — {hashlib.sha256(r.content).hexdigest()}")
        print(name, len(r.content), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(page=PAGE, file_url=FILE_URL.format(name="<file>"),
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
