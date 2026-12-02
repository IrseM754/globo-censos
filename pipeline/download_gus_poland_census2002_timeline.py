"""Download the Polish 2002 census (NSP 2002, census moment 20 May 2002) tables by voivodeship on nationality, language
used at home, country of birth and citizenship (GUS, Statistics Poland; no key), for the timeline (QUESTIONS.md Q84).

Two GUS pages, saved as-is with the workbooks they link:
  - "Wyniki Narodowego Spisu Powszechnego Ludności i Mieszkań 2002 w zakresie deklarowanej narodowości oraz języka
    używanego w domu": nsp2002_tabl3.xls (declared nationality by voivodeship) and nsp2002_tabl8.xls (language used
    at home by voivodeship);
  - "Ludność. Stan i struktura demograficzno-społeczna" (NSP 2002 publication, 2003): its workbook of all tables,
    of which TABLICA 27 (country of birth by voivodeship) and TABLICA 29 (citizenship by voivodeship) are used.
NSP 2002 asked no question on religion. GUS allows copying and use in own works on condition that the source is given
(https://stat.gov.pl/copyright), so the raw files are versioned.

Usage: .venv\\Scripts\\python.exe pipeline/download_gus_poland_census2002_timeline.py
Writes data/raw/polska/gus_census2002_timeline/{files below, SOURCE.md}.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

NSP = "https://stat.gov.pl/spisy-powszechne/narodowe-spisy-powszechne/narodowy-spis-powszechny-2002/"
DL = "https://stat.gov.pl/download/gfx/portalinformacyjny/pl/"
FILES = {   # saved name: URL
    "page_nationality_language.html": NSP + "wyniki-narodowego-spisu-powszechnego-2002-narodowosci-oraz-jezyka",
    "nsp2002_tabl3.xls": DL + "defaultstronaopisowa/5743/1/1/nsp2002_tabl3.xls",
    "nsp2002_tabl8.xls": DL + "defaultstronaopisowa/5743/1/1/nsp2002_tabl8.xls",
    "page_population.html": NSP + "ludnosc-stan-i-struktura-demograficzno-spoleczna-nsp-2002,4,1.html",
    "nsp2002_ludnosc_stan_i_struktura_demograficzno_spoleczna.xls":
        DL + "defaultaktualnosci/5738/4/1/1/nsp2002_ludnosc_stan_i_struktura_demograficzno_spoleczna.xls",
}
LICENCE = "https://stat.gov.pl/copyright"
OUT_DIR = schema.RAW_DIR / "polska" / "gus_census2002_timeline"
USER_AGENT = "globo-censos data pipeline"

SOURCE_MD = """# GUS — National Census of Population and Housing 2002 (NSP 2002): nationality, language, country of birth, citizenship (timeline)

- **Pages**: "Wyniki Narodowego Spisu Powszechnego Ludności i Mieszkań 2002 w zakresie deklarowanej narodowości oraz
  języka używanego w domu" (saved as `page_nationality_language.html`) and "Ludność. Stan i struktura
  demograficzno-społeczna - NSP 2002" (saved as `page_population.html`).
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: {licence} (copying and use allowed with the source cited). Source to cite: Statistics Poland (GUS),
  National Census of Population and Housing 2002.
- **Reference date**: census moment, midnight 20/21 May 2002; population actually living in Poland ("ludność faktycznie zamieszkała").
  NSP 2002 asked no question on religion.
- **Tables used**: `nsp2002_tabl3.xls` (TABELA 3, declared nationality by voivodeship: one declaration per person;
  "Polska", the non-Polish nationalities listed, "pozostałe", "niepolska-nieustalona", "Nieustalona"),
  `nsp2002_tabl8.xls` (TAB. 8, language used at home by voivodeship: up to two non-Polish languages per person; the
  languages listed "w tym", i.e. not all of them), and in the publication workbook TABLICA 27 (country of birth by
  voivodeship: born in Poland, born abroad with the countries listed "w tym" and "Kraj nieustalony", place of birth
  not established) and TABLICA 29 (citizenship by voivodeship: Polish only, Polish and other, non-Polish, not
  established).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_gus_poland_census2002_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=300, headers={"User-Agent": USER_AGENT})
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10)
    raise AssertionError


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls, files = [], []
    for name, url in FILES.items():
        content = get(url)
        if name.endswith(".xls") and not content.startswith(b"\xd0\xcf\x11\xe0"):
            raise ValueError(f"{url}: not an Excel 97 file")
        (OUT_DIR / name).write_bytes(content)
        urls.append(f"  - {url}")
        files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
        print(name, len(content), "bytes")
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(urls="\n".join(urls), date=dt.date.today().isoformat(), licence=LICENCE,
                         files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
