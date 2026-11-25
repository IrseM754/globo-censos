"""Download Slovakia's annual population statistics by citizenship and by country of birth (population balance
cubes om7003rr and om7001rr of the Statistical Office of the Slovak Republic, permanently resident population on
31 December) from the open-data API of STATdata (statdata.statistics.sk, the successor of DATAcube; no key).

Newer than the Eurostat Census 2021 hub (QUESTIONS.md Q48: the newest official figure wins where it is published).
Published for the Slovak Republic, the NUTS 2 regions, the 8 self-governing regions (kraje = NUTS 3) and the 79
districts (okresy). Each cube is downloaded whole as the open-data CSV zip, in English (`lang=EN`) and in Slovak
(`lang=SK`), and saved as-is to data/raw/slovensko/susr_register/ with a SOURCE.md (SHA-256 recorded). Licence
CC BY 4.0 (open data of the Statistical Office, as for the 2021 census), so the raw files are versioned.

Usage: python download_susr_slovakia_register.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://statdata.statistics.sk/public/api/dc"
DOWNLOAD = API + "/opendata/cube/dataset/{cube}/download?type=CSV&lang={lang}"
INFO = API + "/public/{cube}/info"
OUT_DIR = schema.RAW_DIR / "slovensko" / "susr_register"
CUBES = {"om7003rr": "citizenship", "om7001rr": "country of birth"}
LANGS = ("EN", "SK")
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Statistical Office of the Slovak Republic — population balance by citizenship and by country of birth, 31 December {year}

- **Cubes** (STATdata, section "Obyvateľstvo > Bilancie obyvateľstva"):
  - `om7003rr` "Bilancia podľa štátneho občianstva a pohlavia - SR-oblasť-kraj-okres, m-v"
    (English: "Dem. Balance by Citizenship,Sex - SR-Area-Reg-District,U-R").
  - `om7001rr` "Bilancia podľa krajiny narodenia a pohlavia - SR-oblasť-kraj-okres, m-v"
    (English: "Dem. Bal. by Coun. of Bir. and Sex-SR-Area-Reg-Dis,U-R").
  Indicator U_OM_0005 "Permanently living population on 31 December" (Slovak: "Trvalo bývajúce obyvateľstvo k 31.
  decembru"), sex = total, every country (citizenship / country of birth), year {year}.
- **API**: open-data API of STATdata, {api} (no key): `GET /public/<cube>/info` (metadata, saved as
  `<cube>.info.json`) and `GET /opendata/cube/dataset/<cube>/download?type=CSV&lang=EN|SK` (zip: data CSV,
  `structure.csv`, `codelists/`).
- **Download date**: {date}
- **Licence**: open data of the Statistical Office of the Slovak Republic, Creative Commons Attribution 4.0
  (CC BY 4.0) — https://slovak.statistics.sk/wps/portal/ext/Databases/Open_data/ ("All information is subject to the
  license terms of the Creative Commons Attribution License (cc-by) 4.0"). Source to cite: Statistical Office of the
  Slovak Republic, STATdata.
- **Reference date**: 31 December {year} (annual population balance, from the register-based population statistics).
  Shown as "population register, 31 Dec {year}" (QUESTIONS.md Q11, Q48), never as a census.
- **Territories** (`e_nuts14_code`): SK0 (country), SK01-SK04 (NUTS 2), SK010-SK042 (kraje = NUTS 3), 79 okresy
  (SK0101-SK042B) and aggregates that are not partitions of the country at one level (`SK_CAP` Bratislava city,
  `SK0422_0425` Košice city, `URBN`/`RURN` urban/rural): the transform keeps only SK0, NUTS 2 and NUTS 3.
- **Files** (versioned; regenerate with `pipeline/download_susr_slovakia_register.py`):
{files}
- **Variables used** (transform: `pipeline/transform_susr_slovakia_register.py`): citizenship -> `citizenship_country`,
  country of birth -> `country_of_birth`, for NUTS 0 SK, the NUTS 2 regions and the kraje (NUTS 3). The "Total"
  row is not a category; the countries add up exactly to it in every territory, and the kraje to the country (checked).
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=300)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))
    raise AssertionError


def save(path: Path, content: bytes, lines: list[str], url: str) -> None:
    path.write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
    print(path.name, len(content), "bytes")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    years: set[str] = set()
    for cube in CUBES:
        url = INFO.format(cube=cube)
        content = get(url)
        info = json.loads(content)
        years.add(info["timePeriodTo"][:4])
        save(OUT_DIR / f"{cube}.info.json", content, lines, url)
        for lang in LANGS:
            url = DOWNLOAD.format(cube=cube, lang=lang)
            content = get(url)
            zipfile.ZipFile(io.BytesIO(content)).testzip()  # must be a valid zip, not an error message
            save(OUT_DIR / f"{cube}_{lang}.zip", content, lines, url)
    if len(years) != 1:
        raise ValueError(f"cubes end in different years: {years}")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API, year=years.pop(), date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
