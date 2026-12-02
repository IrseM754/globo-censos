"""Download the Czech 2011 census open data on the population (ČSÚ, "Výběr údajů ze SLDB 2011 za obyvatelstvo"),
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
    for name, url in downloads:
        content = get(url)
        if name.endswith(".zip") and not content.startswith(b"PK"):
            raise ValueError(f"{url}: not a zip file")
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
