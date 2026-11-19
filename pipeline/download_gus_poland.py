"""Download the Polish 2021 census (NSP 2021) workbooks on national-ethnic identity, language used at home and
religious denomination for the country and its territorial units (GUS, Statistics Poland; no key).

The three "dane NSP 2021 dla kraju i jednostek podziału terytorialnego" workbooks (published 20 Dec 2023 on the
page below) are saved as-is to data/raw/polska/gus_census2021/ with a SOURCE.md. GUS allows copying and use in
own works on condition that the source is given (https://stat.gov.pl/copyright), so the raw files are versioned.

Usage: python download_gus_poland.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = ("https://stat.gov.pl/spisy-powszechne/nsp-2021/nsp-2021-wyniki-ostateczne/tablice-z-ostatecznymi-danymi-w-"
        "zakresie-przynaleznosci-narodowo-etnicznej-jezyka-uzywanego-w-domu-oraz-przynaleznosci-do-wyznania-"
        "religijnego,10,1.html")
BASE = "https://stat.gov.pl/download/gfx/portalinformacyjny/pl/defaultaktualnosci/6536/10/1/1/"
FILES = {
    "ethnicity.xlsx": "przynaleznosc_narodowo-etniczna_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_"
                      "terytorialnego_v2.xlsx",
    "language_at_home.xlsx": "jezyk_uzywany_w_domu_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_"
                             "terytorialnego.xlsx",
    "religion.xlsx": "przynaleznosc_wyznaniowa_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_terytorialnego_1.xlsx",
}
LICENCE = "https://stat.gov.pl/copyright"
OUT_DIR = schema.RAW_DIR / "polska" / "gus_census2021"

SOURCE_MD = """# GUS — National Population and Housing Census 2021 (NSP 2021): national-ethnic identity, language used at home, religious denomination (Statistics Poland)

- **Page**: {page} ("Tablice z ostatecznymi danymi w zakresie przynależności narodowo-etnicznej, języka używanego
  w domu oraz przynależności do wyznania religijnego"; the three workbooks below were added on 20 Dec 2023).
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: GUS copyright notice ({licence}): no objection to copying files and pages, including into own
  works, on condition that the source is given. Source to cite: Statistics Poland (GUS), National Population and
  Housing Census 2021. Raw files versioned.
- **Reference year**: 2021 (census reference date 31 March 2021; final results).
- **Sheets used** (Polish only; GUS publishes no English edition of these tables):
  - `ethnicity.xlsx`: `TABL. 1` country (all identities, alphabetical), `TABL. 3` voivodeships (identities with
    at least 3 persons in the voivodeship), `TABL. 5` gminas (identities with at least 10 persons in the gmina).
    Respondents could give two national-ethnic identities, so the items add up to more than the population
    (footnote of every table).
  - `language_at_home.xlsx`: `TABL. 1`, `TABL. 3`, `TABL. 5`, same layout and thresholds; respondents could give
    more than one language.
  - `religion.xlsx`: `TABL.2` country (all denominations, flat list), `TABL.5` voivodeships (hierarchy of groups
    with the classification level in a column), `TABL.7` gminas (denominations with at least 10 persons in the
    gmina). One answer per person; the question was voluntary ("Odmawiający odpowiedzi" = refused).
  Region codes are TERYT: 2 digits voivodeship, 7 digits gmina (woj + powiat + gmina + gmina type).
- **Files**:
{files}
- Transform: `pipeline/transform_gus_poland.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls, files = [], []
    for name, remote in FILES.items():
        url = BASE + remote
        r = requests.get(url, headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{url}: not an xlsx file")
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        urls.append(f"  - {url}")
        files.append(f"  - `{name}` = `{remote}` ({len(r.content)} bytes, SHA-256 {sha})")
        print(name, len(r.content), "bytes", sha)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, urls="\n".join(urls), licence=LICENCE, date=dt.date.today().isoformat(),
                         files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
