"""Download the Slovak 2021 census (SODB 2021) basic results on ethnicity, mother tongue and religious belief.

The census website www.scitanie.sk renders its "Population - Basic results" tables from static JSON files
(base URL in the page attribute `data-base-disem-url`); this script saves, as-is, the files for the whole
country (SR), all regions (kraje, KR) and all municipalities (OB) of indicators 11 (ethnicity), 12 (second
ethnicity), 14 (mother tongue) and 15 (religious belief) to data/raw/slovensko/susr_census2021/ with a SOURCE.md.
The municipal files are ~200 MB each (padded JSON), so the raw files are not versioned (.gitignore); SHA-256 in
SOURCE.md. SOURCE.md lists every file present in the folder, with the date each one was downloaded.

Usage: python download_susr_slovakia.py [indicator ...]     (default: all indicators)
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

PAGE = "https://www.scitanie.sk/en/population/basic-results/structure-of-population-by-ethnicity/SR/SK0/SR"
BASE = "https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/"
LICENCE = ("https://slovak.statistics.sk/wps/portal/ext/Databases/Open_data/ (Statistical Office of the Slovak "
           "Republic open data: \"All information is subject to the license terms of the Creative Commons "
           "Attribution License (cc-by) 4.0\")")
INDICATORS = {"11": "ethnicity", "12": "second (another) ethnicity", "14": "mother tongue",
              "15": "religious belief"}
UNITS = {"SR": "country", "KR": "all regions (kraje)", "OB": "all municipalities"}
OUT_DIR = schema.RAW_DIR / "slovensko" / "susr_census2021"

SOURCE_MD = """# ŠÚ SR — Population and Housing Census 2021 (SODB 2021): ethnicity, second ethnicity, mother tongue, religious belief (Statistical Office of the Slovak Republic)

- **Page**: {page} ("Population - Basic results"; the tables of www.scitanie.sk are rendered from the static JSON
  files below, the ones its XLSX/CSV export buttons use; files for the country, "All regions in the SR" and
  "All municipalities in the SR").
- **URLs**:
{urls}
- **Download date**: {date} (per file below)
- **Licence**: {licence}. www.scitanie.sk itself shows no separate licence notice. Source to cite: Statistical
  Office of the Slovak Republic, Population and Housing Census 2021. Raw files **not versioned** because of their
  size (~600 MB); regenerate with the script.
- **Reference year**: 2021 (census reference moment 1 January 2021; population with permanent residence).
- **Layout**: `table.names` = categories with Slovak (`name`) and English (`name_en`) labels as published,
  `table.data` = {{territory code: {{name, types: {{category code: {{value, portion}}}}}}}}; `total` = all persons.
  Territory codes: SK0 (country), NUTS3 codes for kraje (SK010 ... SK042), municipality codes SK0<NUTS3 digits><okres
  digit><6-digit municipality code> (the last 6 digits = GISCO LAU `SK_<code>`).
  - Indicator 11 `Z01_11_*`: ethnicity (first stated ethnicity; one answer per person) incl. "iná" (other) and
    "nezistená" (not ascertained).
  - Indicator 12 `Z01_12_*`: "Number of population by another ethnicity" (second stated ethnicity, an optional
    question); `total` = persons with a second ethnicity recorded (incl. "nezistená"), not the whole population.
  - Indicator 14 `Z01_14_*`: mother tongue. Indicator 15 `Z01_15_*`: religious belief.
- **Files** (not versioned):
{files}
- Transform: `pipeline/transform_susr_slovakia.py`.
"""


def main(argv: list[str]) -> int:
    wanted = argv or list(INDICATORS)
    if set(wanted) - set(INDICATORS):
        raise SystemExit(f"unknown indicators {sorted(set(wanted) - set(INDICATORS))}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for ind in wanted:
        for unit in UNITS:
            name = f"Z01_{ind}_SR_SK0_{unit}.json"
            url = f"{BASE}{name}?v=10"
            r = requests.get(url, headers={"User-Agent": "census-globe-pipeline"}, timeout=900)
            r.raise_for_status()
            if not r.content.lstrip(b"\xef\xbb\xbf \r\n").startswith(b"{"):
                raise ValueError(f"{url}: not JSON")
            (OUT_DIR / name).write_bytes(r.content)
            print(name, len(r.content), "bytes")
            time.sleep(1)
    urls, files, dates = [], [], set()
    for ind in INDICATORS:
        for unit in UNITS:
            name = f"Z01_{ind}_SR_SK0_{unit}.json"
            path = OUT_DIR / name
            if not path.exists():
                continue
            data = path.read_bytes()
            day = dt.date.fromtimestamp(path.stat().st_mtime).isoformat()
            dates.add(day)
            urls.append(f"  - {BASE}{name}?v=10")
            files.append(f"  - `{name}` ({len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}, "
                         f"downloaded {day})")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, urls="\n".join(urls), licence=LICENCE, date=", ".join(sorted(dates)),
                         files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
