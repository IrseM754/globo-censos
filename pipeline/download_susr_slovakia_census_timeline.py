"""Download the Slovak censuses of 2001 and 2011 (Statistical Office of the Slovak Republic, ŠÚ SR) for the timeline
(QUESTIONS.md Q84): the STATdata census time-series cubes by ethnicity, mother tongue, religion and citizenship.

STATdata (statdata.statistics.sk, the successor of DATAcube) publishes, in the section "Obyvateľstvo > Sčítanie
obyvateľov, domov a bytov > Obyvateľstvo", the cubes "SODB - Obyvateľstvo podľa pohlavia, vekových skupín (0 – 14,
15 – 64, 65+) a ..." for the censuses 1980, 1991, 2001, 2011 and 2021, for the country, the NUTS 2 areas, the kraje,
the okresy and the municipalities (indicator U_OM_0103 "Stav obyvateľstva k rozhodujúcemu okamihu sčítania"):
  om7804rr  mother tongue     om7805rr  religion     om7806rr  nationality (ethnicity)     om7807rr  citizenship
Each cube is downloaded whole as the open-data CSV zip in Slovak (`lang=SK`; the codelists in the zip carry the
Slovak and English labels), with its metadata (`/public/<cube>/info`) and its notes (`/public/notes/<cube>`, which
state the territorial structure used), plus the ŠÚ SR page on the history of censuses (census reference dates).
Licence CC BY 4.0 (open data of the Statistical Office, as for download_susr_slovakia_register.py).

Usage:  .venv\\Scripts\\python.exe pipeline/download_susr_slovakia_census_timeline.py
Writes data/raw/slovensko/susr_census_timeline/{files below, SOURCE.md}.
"""
from __future__ import annotations

import datetime as dt
import io
import json
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import download_susr_slovakia_register as reg  # noqa: E402  (same API, retries and saving helpers)
import schema  # noqa: E402

OUT_DIR = schema.RAW_DIR / "slovensko" / "susr_census_timeline"
CUBES = {"om7804rr": "mother tongue", "om7805rr": "religion", "om7806rr": "nationality", "om7807rr": "citizenship"}
LANG = "SK"
NOTES = reg.API + "/public/notes/{cube}"
HISTORY = "https://www.scitanie.sk/o-scitani/historia-scitania-v-sr-1918-2021"

SOURCE_MD = """# Statistical Office of the Slovak Republic — Population and Housing Censuses 2001 and 2011 (SODB 2001, SODB 2011): ethnicity, mother tongue, religion, citizenship (timeline)

- **Cubes** (STATdata, section "Obyvateľstvo > Sčítanie obyvateľov, domov a bytov > Obyvateľstvo"; censuses 1980,
  1991, 2001, 2011 and 2021; only 2001 and 2011 are used):
{cubes}
  Indicator U_OM_0103 "Stav obyvateľstva k rozhodujúcemu okamihu sčítania" (English: "Permanently living population
  on date of cenzus"); dimensions sex, age group (0-14, 15-64, 65+, unknown), the category, territory, year.
- **API**: open-data API of STATdata, {api} (no key): `GET /public/<cube>/info` (metadata, saved as
  `<cube>.info.json`), `GET /public/notes/<cube>` (cube notes, saved as `<cube>.notes.json`) and
  `GET /opendata/cube/dataset/<cube>/download?type=CSV&lang=SK` (zip: data CSV, `structure.csv`, `codelists/` with
  Slovak and English labels).
- **Reference dates**: page {history} ("História sčítania v SR 1918 - 2021", saved as `history.html`): decisive
  moment of the 2001 census 26 May 2001; the 2011 census was taken as of 21 May 2011. Population with permanent
  residence in Slovakia.
- **Territorial structure** (cube notes): areas (NUTS 2), kraje and okresy in the current administrative division
  (valid since 1996); municipalities in the division valid in the year of each census; military district Valaškovce
  left out (no population).
- **Download date**: {date}
- **Licence**: open data of the Statistical Office of the Slovak Republic, Creative Commons Attribution 4.0
  (CC BY 4.0) — https://slovak.statistics.sk/wps/portal/ext/Databases/Open_data/ ("All information is subject to the
  license terms of the Creative Commons Attribution License (cc-by) 4.0"). Source to cite: Statistical Office of the
  Slovak Republic, Population and Housing Censuses 2001 and 2011 (STATdata).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_susr_slovakia_census_timeline.py`.
- **Files** (regenerate with `pipeline/download_susr_slovakia_census_timeline.py`):
{files}
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    cubes: list[str] = []
    for cube in CUBES:
        url = reg.INFO.format(cube=cube)
        content = reg.get(url)
        info = json.loads(content)
        if info.get("publicId") != cube:
            raise ValueError(f"{url}: unexpected metadata")
        cubes.append(f"  - `{cube}` \"{info['nameSk'].strip()}\" (English: \"{info['nameEn'].strip()}\"), "
                     f"last data change {info['lastDataChange'][:10]}.")
        reg.save(OUT_DIR / f"{cube}.info.json", content, lines, url)
        url = NOTES.format(cube=cube)
        content = reg.get(url)
        json.loads(content)
        reg.save(OUT_DIR / f"{cube}.notes.json", content, lines, url)
        url = reg.DOWNLOAD.format(cube=cube, lang=LANG)
        content = reg.get(url)
        if zipfile.ZipFile(io.BytesIO(content)).testzip() is not None:  # must be a valid zip, not an error message
            raise ValueError(f"{url}: corrupt zip")
        reg.save(OUT_DIR / f"{cube}_{LANG}.zip", content, lines, url)
        time.sleep(1)
    content = reg.get(HISTORY)
    if "26. máj 2001" not in content.decode("utf-8", "replace"):
        raise ValueError(f"{HISTORY}: the 2001 census date is no longer on the page")
    reg.save(OUT_DIR / "history.html", content, lines, HISTORY)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(cubes="\n".join(cubes), api=reg.API, history=HISTORY, date=dt.date.today().isoformat(),
                         files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
