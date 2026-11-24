"""Download San Marino's resident population by citizenship (Ufficio Nazionale di Statistica, register).

The Ufficio Nazionale di Statistica della Repubblica di San Marino publishes, under "Dati statistici -> Popolazione ->
Struttura demografica", a monthly Excel workbook "Popolazione presente per cittadinanza": the population with
residence in the civil register ("Popolazione con Residenza anagrafica") by citizenship (Sammarinesi, Italiani,
Altri) and sex, plus the holders of a stay permit ("Popolazione Soggiornante"), for the whole country only (no
breakdown by castello; QUESTIONS.md Q40 = A: San Marino drawn as one unit).

The link to the workbook carries a content-repository id that changes when the file is replaced, so it is read
from the "Struttura demografica" page on every run.

Licence, as printed in the workbook itself: "I dati elaborati sono patrimonio della collettività: è consentito il
loro utilizzo e la loro pubblicazione con la citazione della fonte" (use and publication allowed, citing the source).
The workbook is small (~10 KB) and versioned.

Saves, as-is, to data/raw/san_marino/statistica_cittadinanza/:
  popolazione_presente_per_cittadinanza.xlsx
and a SOURCE.md (SHA-256 recorded).

Usage: python download_statistica_sanmarino.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.statistica.sm/pub1/StatisticaSM/Dati-statistici/Popolazione/Struttura-Demografica.html"
FILE_NAME = "popolazione_presente_per_cittadinanza.xlsx"
OUT_DIR = schema.RAW_DIR / "san_marino" / "statistica_cittadinanza"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Ufficio Nazionale di Statistica (San Marino) — population by citizenship

- **Publisher**: Ufficio Nazionale di Statistica della Repubblica di San Marino (Ufficio Informatica, Tecnologia,
  Dati e Statistica).
- **Page**: {page} ("Dati statistici -> Popolazione -> Struttura demografica").
- **File**: `{name}` — {url} ({size} bytes, SHA-256 {sha})
- **Content**: "Popolazione presente per cittadinanza": population with residence in the civil register
  ("Popolazione con Residenza anagrafica") by citizenship (Sammarinesi, Italiani, Altri) and sex, and holders of a
  stay permit ("Popolazione Soggiornante"); yearly columns (2016-) and the months of the last two years. Whole
  country only (no breakdown by castello).
- **Reference date used**: the latest yearly column (its figures equal the December column of the monthly
  series), i.e. the register at the end of the year.
- **Download date**: {date}
- **Licence**: as printed in the workbook: "I dati elaborati sono patrimonio della collettività: è consentito il
  loro utilizzo e la loro pubblicazione con la citazione della fonte" (use and publication allowed, citing the
  source). File versioned. Cited as "Ufficio Nazionale di Statistica della Repubblica di San Marino".
- **Variable used** (transform: `pipeline/transform_statistica_sanmarino.py`): citizenship of the resident
  population -> `citizenship_country`; San Marino drawn as one unit (QUESTIONS.md Q40 = A), boundary version SMADM2017.
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    return r.content


def find_link(html: str) -> str:
    links = sorted(set(re.findall(r'href="([^"]*/' + re.escape(FILE_NAME) + r')"', html)))
    if len(links) != 1:
        raise ValueError(f"expected one link to {FILE_NAME} on the page, found {links}")
    return urljoin(PAGE, links[0])


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    url = find_link(get(PAGE).decode("utf-8", "replace"))
    content = get(url)
    if not content.startswith(b"PK"):
        raise ValueError(f"{url} is not an xlsx file")
    (OUT_DIR / FILE_NAME).write_bytes(content)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, name=FILE_NAME, url=url, size=len(content),
                         sha=hashlib.sha256(content).hexdigest(), date=dt.date.today().isoformat()),
        encoding="utf-8")
    print(OUT_DIR / FILE_NAME, len(content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
