"""Download the Polish 2011 census (NSP 2011) tables on national-ethnic identity, language and religion (GUS,
Statistics Poland; no key), for the timeline (QUESTIONS.md Q84).

The publication "Struktura narodowo-etniczna, językowa i wyznaniowa ludności Polski - NSP 2011" (10 Dec 2015) comes
with a zip of five workbooks (tables 1-79): national full lists of the answers (Tab6, Tab21, Twz43) and, in the
"electronic only" workbook, the tables by voivodeship and powiat. This script saves the page, the zip as-is and
the workbooks it contains to data/raw/polska/gus_census2011_timeline/ with a SOURCE.md. GUS allows copying and use
in own works on condition that the source is given (https://stat.gov.pl/copyright), so the raw files are versioned.

Usage: .venv\\Scripts\\python.exe pipeline/download_gus_poland_census2011_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = ("https://stat.gov.pl/spisy-powszechne/nsp-2011/nsp-2011-wyniki/"
        "struktura-narodowo-etniczna-jezykowa-i-wyznaniowa-ludnosci-polski-nsp-2011,22,1.html")
ZIP = ("https://stat.gov.pl/download/gfx/portalinformacyjny/pl/defaultaktualnosci/5670/22/1/1/"
       "struktura_narodowo-etniczna_jezykowa_i_wyznaniowa_ludnosci_polski_-_nsp_2011.zip")
LICENCE = "https://stat.gov.pl/copyright"
OUT_DIR = schema.RAW_DIR / "polska" / "gus_census2011_timeline"

SOURCE_MD = """# GUS — National Population and Housing Census 2011 (NSP 2011): national-ethnic, language and religious structure (timeline)

- **Page**: {page} ("Struktura narodowo-etniczna, językowa i wyznaniowa ludności Polski - NSP 2011", published
  10 Dec 2015; saved as `page.html`).
- **URL**: {zip} (zip of the publication's tables in MS Excel; saved as-is and unpacked below).
- **Download date**: {date}
- **Licence**: {licence} (copying and use allowed with the source cited). Source to cite: Statistics Poland (GUS),
  National Population and Housing Census 2011.
- **Reference date**: 31 March 2011 (census moment). NSP 2011 combined registers with a 20 % sample survey: every
  figure comes with a precision indicator ("Wskaźnik precyzji").
- **Tables used**: Tab6 (identity, country, full list), Tab54 (identity by voivodeship), Tab21 / Tab58 (language
  used at home), Twz43 / Tab74 (religion); row "OGÓŁEM" of Tab9 (Polish citizenship) and Tab10 (place of birth), country only. Identity (up to two declarations) and language (several) are
  multiple-response; the voivodeship tables list the answers of at least 200 persons and the country gives smaller
  ones as ranges.
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_gus_poland_census2011_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def get(url: str) -> bytes:
    r = requests.get(url, timeout=300, headers={"User-Agent": "globo-censos data pipeline"})
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page, data = get(PAGE), get(ZIP)
    if not data.startswith(b"PK"):
        raise ValueError("not a zip file")
    saved = {"page.html": page, "nsp2011_struktura_narodowo-etniczna.zip": data}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in z.namelist():
            if not name.endswith(".xlsx") or "/" in name or ".." in name:
                raise ValueError(f"unexpected member {name}")
            saved[name] = z.read(name)
    files = []
    for name, content in saved.items():
        (OUT_DIR / name).write_bytes(content)
        files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
        print(name, len(content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, zip=ZIP, date=dt.date.today().isoformat(), licence=LICENCE, files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
