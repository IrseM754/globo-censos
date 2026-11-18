"""Download the Serbian 2022 census Excel tables used by the pipeline (RZS, no key).

Source page: https://popis2022.stat.gov.rs/en-US/popisni-podaci-eksel-tabele/ ("Census 2022 -
excel tables"). Four tables, saved as-is to data/raw/srbija/rzs_census2022/ with a SOURCE.md
(SHA-256 of every file recorded there). They are small (< 1 MB) and versioned.

Usage: python download_rzs_serbia.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://popis2022.stat.gov.rs/media/"
PAGE = "https://popis2022.stat.gov.rs/en-US/popisni-podaci-eksel-tabele/"
OUT_DIR = schema.RAW_DIR / "srbija" / "rzs_census2022"
# local file name -> (path under BASE, section of the source page, description)
FILES = {
    "areas_1_ethnicity.xlsx": (
        "31376/1_stanovnistvo-prema-nacionalnoj-pripadnosti.xlsx", "Areas",
        "Population by ethnicity (nacionalna pripadnost), by areas"),
    "areas_8_place_of_birth_citizenship.xlsx": (
        "31383/8_stanovnistvo-prema-mestu-rodjenja-i-drzavljanstvu.xlsx", "Areas",
        "Population by the place of birth and citizenship, by areas"),
    "municipalities_6_religion.xlsx": (
        "31365/6_stanovnistvo-prema-veroispovesti.xlsx", "Municipalities",
        "Population by religion and sex, by municipalities and cities (area rows included)"),
    "municipalities_7_mother_tongue.xls": (
        "31366/7_stanovnistvo-prema-maternjem-jeziku.xls", "Municipalities",
        "Population by mother tongue and sex, by municipalities and cities (area rows included)"),
}

SOURCE_MD = """# RZS — 2022 Census of Population, Households and Dwellings: Excel tables (Statistical Office of the Republic of Serbia)

- **Source page**: {page} (sections "Areas" and "Municipalities")
- **Download date**: {date}
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): files and statistical data
  "may be downloaded, reproduced, distributed, shared, and used for commercial and non-commercial purposes
  (unless otherwise indicated), provided that any changes to the data are clearly indicated" and SORS is cited.
  Source: Statistical Office of the Republic of Serbia (SORS/RZS), 2022 Census. Changes made by this project:
  only reshaping to the common long format and computing shares (value / published Total).
- **Reference year**: 2022 (census reference moment 30 September 2022, 24:00).
- **Coverage**: the census was not conducted in AP Kosovo and Metohija; its row in every table is `...`
  ("data not available"). Serbia's NUTS2024 regions do not include that territory.
- **Files** (saved as published; regenerate with `pipeline/download_rzs_serbia.py`):
{files}
- **Variables used** (transform: `pipeline/transform_rzs_serbia.py`):
  - ethnicity (национална припадност) -> `ethnicity`
  - religion (вероисповест) -> `religion`
  - mother tongue (матерњи језик) -> `mother_tongue`
  - place of birth (Serbia / countries of the former SFRY before or after independence / other countries / unknown) -> `place_of_birth`
  - citizenship status (Serbian / Serbian and another / another country / stateless) -> `citizenship`
- **Labels**: bilingual as published (Serbian Cyrillic and English); `category` keeps the Cyrillic label and
  `config/categories.yaml` takes the English label published by RZS.
- **Geography**: areas (области, 24 + City of Belgrade) = NUTS 3 (NUTS2024 RS1xx/RS2xx); regions = NUTS 2;
  Republic = NUTS 0 (RS). Municipalities/cities (LAU) are in two of the files but not used yet (no LAU geometry).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, (path, section, desc) in FILES.items():
        url = BASE + path
        r = requests.get(url, headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
        r.raise_for_status()
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{name}` — {desc} (section \"{section}\"); {url} "
                     f"({len(r.content)} bytes, SHA-256 {sha})")
        print(name, len(r.content), "bytes", sha)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
