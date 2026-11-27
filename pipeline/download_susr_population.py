"""Download Slovakia's population by municipality (STATdata cube om7101rr of the Statistical Office of the Slovak
Republic, permanently resident population at the beginning of each year) for the F2 total-population field.

Phase 0c, F2 (QUESTIONS.md Q58.3): the total population of each region, from the most recent official population
statistic. The cube covers the Slovak Republic, NUTS 2, kraje, okresy and the 2927 municipalities (obce, incl. the
city parts of Bratislava and Kosice), 1993 to the newest year. It is downloaded whole as the open-data CSV zip in
Slovak (`lang=SK`; the municipality names are the official Slovak ones in both editions) with the cube metadata, and
saved as-is to data/raw/slovensko/susr_population/ with a SOURCE.md (SHA-256 recorded). Licence CC BY 4.0 (open data
of the Statistical Office, as for download_susr_slovakia_register.py), so the raw files are versioned (~1.2 MB).

Usage: python download_susr_population.py
"""
from __future__ import annotations

import datetime as dt
import io
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import download_susr_slovakia_register as reg  # noqa: E402  (same API, retries and saving helpers)
import schema  # noqa: E402

OUT_DIR = schema.RAW_DIR / "slovensko" / "susr_population"
CUBE = "om7101rr"
LANG = "SK"

SOURCE_MD = """# Statistical Office of the Slovak Republic — population by municipality, 1 January {year} (STATdata om7101rr)

- **Cube**: `om7101rr` "Počet obyvateľov podľa pohlavia - SR-oblasť-kraj-okres-obec, m-v (ročne)"
  (English: "Number of the Population by Sex - Municipalities (yearly)"), last data change {changed}.
  Indicator U_OM_0055 "Stav trvale bývajúceho obyvateľstva na začiatku obdobia" (English: "Population as of the
  beginning of a given period"), i.e. the permanently resident population on 1 January; sex: total, males, females;
  years 1993-{year}.
- **API**: open-data API of STATdata, {api} (no key): `GET /public/{cube}/info` (metadata, saved as
  `{cube}.info.json`) and `GET /opendata/cube/dataset/{cube}/download?type=CSV&lang=SK` (zip: data CSV,
  `structure.csv`, `codelists/`).
- **Download date**: {date}
- **Licence**: open data of the Statistical Office of the Slovak Republic, Creative Commons Attribution 4.0
  (CC BY 4.0) — https://slovak.statistics.sk/wps/portal/ext/Databases/Open_data/ ("All information is subject to the
  license terms of the Creative Commons Attribution License (cc-by) 4.0"). Source to cite: Statistical Office of the
  Slovak Republic, STATdata.
- **Reference date**: 1 January {year} (newest year of the cube; the start-of-year stock of the register-based
  population statistics, equal to the end of the previous year).
- **Territories**: `e_nuts15_code` = SK0 (country), NUTS 2, kraje, okresy, aggregates (`SK0422_0425` Košice I-IV,
  `URBN`/`RURN`) and the municipalities as SK0 + okres (3 characters) + the 6-digit municipality code, which is the
  GISCO LAU 2024 code `SK_<6 digits>`.
- **Files** (versioned; regenerate with `pipeline/download_susr_population.py`):
{files}
- **Used for** (`pipeline/population_susr_slovakia.py`): total population of each municipality (LAU 2024) in the
  tooltip and panel (Phase 0c F2), never mixed with the map shares.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    url = reg.INFO.format(cube=CUBE)
    content = reg.get(url)
    info = json.loads(content)
    reg.save(OUT_DIR / f"{CUBE}.info.json", content, lines, url)
    url = reg.DOWNLOAD.format(cube=CUBE, lang=LANG)
    content = reg.get(url)
    zipfile.ZipFile(io.BytesIO(content)).testzip()  # must be a valid zip, not an error message
    reg.save(OUT_DIR / f"{CUBE}_{LANG}.zip", content, lines, url)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=reg.API, cube=CUBE, year=info["timePeriodTo"][:4], changed=info["lastDataChange"][:10],
                         date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
