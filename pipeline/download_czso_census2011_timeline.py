"""Download the Czech 2011 census open data and the regional Tab. 614 on the population (ČSÚ, "Výběr údajů ze SLDB 2011 za obyvatelstvo"),
for the timeline (QUESTIONS.md Q84).

ČSÚ publishes, on its open-data page for the 2011 census, one CSV per theme with one row per territory (state,
kraje, okresy, municipalities, ...) and one column per indicator (VSExxxx). The population file holds, among
others, a selection of nationalities (VSE41xx) and of religions (VSE51xx). This script saves, as-is, the zipped
population CSV, its description (XLS, PDF and the HTML dataset documentation) and the page itself.

Usage:  .venv\\Scripts\\python.exe pipeline/download_czso_census2011_timeline.py
Writes data/raw/cesko/czso_census2011_timeline/{files below, SOURCE.md}.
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

PAGE = "https://csu.gov.cz/otevrena_data_pro_vysledky_scitani_lidu_domu_a_bytu_2011_sldb_2011"
LICENCE = "https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu"
BASE = "https://csu.gov.cz/docs/107516/"
FILES = {
    "sldb_obyvatelstvo.zip": "b35af9e5-687a-e876-d2cb-99ab7de4d54d/sldb_obyvatelstvo.zip",
    "sldb2011_vou.xls": "46016b3c-55da-cbb5-55e1-34cf511d84ce/sldb2011_vou.xls",
    "sldb2011_vou.pdf": "5c3588a7-fe61-7e10-7eb2-6ccb3c06e644/sldb2011_vou.pdf",
    "SLDB_OBYVATELSTVO.htm": "55859845-7a0c-356f-d15d-63f80c2b5cc3/SLDB_OBYVATELSTVO.htm",
}
# Tab. 614 of each kraj's volume "Obyvatelstvo, domy, byty a domácnosti podle SLDB 2011" (products
# https://csu.gov.cz/produkty/07000-12-n_2012-02 ... -15): population by age and by nationality, mother tongue,
# religion, education and citizenship, definitive results by usual residence. NUTS 3 code -> path under DOCS.
DOCS = "https://csu.gov.cz/docs/"
TAB614 = {
    "CZ010": "107839/01742dd2-5f9b-210d-16b8-428bb00acb92/7000CZ010_OBKR614.xls",
    "CZ020": "107516/dc98d31b-c565-b625-85c7-85af99d0eb41/7000cz020_obkr614.xls",
    "CZ031": "107516/a202c8d0-2468-5c4b-c869-21d0911f15eb/7000cz031_obkr614.xls",
    "CZ032": "107516/6bde975e-202d-9364-3ca4-50884bbbf8d1/7000cz032_obkr614.xls",
    "CZ041": "107516/09ff7faa-6f55-3493-4d00-48fd0039ab12/7000cz041_obkr614.xls",
    "CZ042": "107516/ca212c00-634b-76db-e627-277c9a3b899e/7000cz042_obkr614.xls",
    "CZ051": "107516/b1f57d1e-adf0-260e-aa26-5d7c03853285/19444955 7000CZ051_OBKR614.xls",
    "CZ052": "107516/3fc127b1-18b6-6635-6d34-4a5586121990/19445537 7000CZ052_OBKR614.xls",
    "CZ053": "107516/90f58b42-e6e7-2520-65aa-640e130407fd/19445983 7000CZ053_OBKR614.xls",
    "CZ063": "107516/a792f6d1-78fc-34fd-1e5e-0a4105976d2a/19904951 7000CZ063_OBKR614.xls",
    "CZ064": "107540/88ea5afb-f0af-2d65-a406-9e77d30a6d77/7000CZ064_OBKR614.xls",
    "CZ071": "107516/7dd2bfcf-eafa-83f2-f88a-40e175338557/19447787 7000CZ071_OBKR614.xls",
    "CZ072": "107516/313913c1-aaaa-98a8-3df9-3a306b5eb65e/19905755 7000CZ072_OBKR614.xls",
    "CZ080": "107815/e7a5590a-116b-62d4-4fb5-c7d8e006f955/7000CZ080_OBKR614.xls",
}
OUT_DIR = schema.RAW_DIR / "cesko" / "czso_census2011_timeline"

SOURCE_MD = """# ČSÚ — Population and Housing Census 2011 (SLDB 2011), open data: selected data on the population (timeline)

- **Page**: {page} ("Výsledky sčítání lidu, domů a bytů 2011 (SLDB 2011)", open data; the page is saved as
  `page.html`).
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: {licence} (ČSÚ terms of use: free re-use with the source cited). Source to cite: Czech Statistical
  Office (ČSÚ), Population and Housing Census 2011.
- **Reference date**: 26 March 2011 (census moment; usual residence), territorial structure of that date.
- **Layout**: `sldb_obyvatelstvo.zip` holds one CSV (one row per territory: `typuz_naz`, `nazev`, `uzcis` = code
  list — 97 state, 100 kraj, 101 okres, 43 municipality, 44 city district, 65 SO ORP, 72 SO HMP — `uzkod`, and one
  column per indicator `VSExxxx`); indicator meanings in `sldb2011_vou.xls` / `.pdf` and `SLDB_OBYVATELSTVO.htm`.
  Used here: VSE4111 (population), VSE41x1 (nationality: Czech, Moravian, Silesian, Slovak, German, Polish, Roma,
  Ukrainian, Vietnamese, not stated), VSE5111 and VSE51x1 (religion: believers not affiliated / affiliated with a
  church or religious society, of whom Roman Catholic, Czechoslovak Hussite, Evangelical Church of Czech Brethren,
  Jehovah's Witnesses, Orthodox; no religious belief; not stated).
- **Tab. 614 by kraj** (`tab614_<NUTS 3 code>.xls`, one per kraj, from the regional volumes "Obyvatelstvo, domy,
  byty a domácnosti podle Sčítání lidu, domů a bytů 2011", https://csu.gov.cz/produkty/07000-12-n_2012-02 … -15):
  population by age and by nationality, mother tongue, religion, education and citizenship; block "1. Muži a ženy
  celkem", column "Obyvatelstvo celkem". Used for the mother tongue (26 languages and sign language listed under
  "z toho", persons with two mother tongues, not stated) and for the citizenship by country (Czech Republic, the
  other EU countries, the countries listed under each group of other countries, dual citizenship, stateless, not
  stated).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_czso_census2011_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=300, headers={"User-Agent": "globo-censos data pipeline"})
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10)
    raise AssertionError


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls, files = [f"  - {PAGE}"], []
    downloads = [("page.html", PAGE)] + [(n, BASE + p) for n, p in FILES.items()]
    downloads += [(f"tab614_{code}.xls", DOCS + path.replace(" ", "%20") + "?version=1.0")
                  for code, path in TAB614.items()]
    for name, url in downloads:
        content = get(url)
        if name.endswith(".zip") and not content.startswith(b"PK"):
            raise ValueError(f"{url}: not a zip file")
        if name.startswith("tab614_") and not content.startswith(b"\xd0\xcf\x11\xe0"):
            raise ValueError(f"{url}: not an xls file")
        (OUT_DIR / name).write_bytes(content)
        if url != PAGE:
            urls.append(f"  - {url}")
        files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
        print(name, len(content), "bytes")
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, urls="\n".join(urls), date=dt.date.today().isoformat(), licence=LICENCE,
                         files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
