"""Download KSH table 1.1.2.3 "Population by country of citizenship and sex" of the 2011 census regional tables
(2001 and 2011 figures) for Hungary and its 20 counties, for the timeline (QUESTIONS.md Q84).

The 2011 census publication "Területi adatok" / "Regional data" (https://www.ksh.hu/nepszamlalas/tables_regional_00,
_01 ... _20 = the country, Budapest and the 19 counties) has one xls per table and territory, in a Hungarian
(docs/tablak/teruleti/XX/XX_1_1_2_3.xls) and an English edition (docs/tables/regional/XX/XX_1_1_2_3_en.xls) with
the same rows. Table 1.1.2.3 gives the population by country of citizenship (12 countries, "other" rests per
continent, stateless) for 2001 and 2011. The xls files do not name their territory, so the Hungarian index page of
each territory (tablak_teruleti_XX, whose <h2> names it) is saved too.

Ethnicity, mother tongue, language with family/friends and religion of 2001 and 2011 are already in
magyarorszag/ksh_census2022_timeline (census database, down to settlements); country of birth is not published by
country in these tables (only "same settlement / other settlement / abroad"), so only citizenship is taken here.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ksh_hungary_census2001_2011_timeline.py
Writes data/raw/magyarorszag/ksh_census2001_2011_timeline/{hu,en}_XX_1_1_2_3.xls, index_XX.html, SOURCE.md.
Licence CC BY 4.0 (www.ksh.hu/copyright_eng); small files, versioned.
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

OUT_DIR = schema.RAW_DIR / "magyarorszag" / "ksh_census2001_2011_timeline"
BASE = "https://www.ksh.hu/nepszamlalas"
TABLE = "1_1_2_3"
TERRITORIES = [f"{i:02d}" for i in range(21)]     # 00 = Hungary, 01 = Budapest, 02-20 = counties
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
LICENCE = ("https://www.ksh.hu/copyright_eng (HCSO terms of use: all content of ksh.hu, including tables, is "
           "published under Creative Commons Attribution 4.0 International (CC BY 4.0); source to cite: "
           "\"Source: HCSO / ksh.hu\")")

SOURCE_MD = """# KSH — Population Census 2011, regional data: population by country of citizenship, 2001 and 2011 (timeline)

- **Publisher**: Központi Statisztikai Hivatal (KSH, Hungarian Central Statistical Office).
- **Pages**: {base}/tables_regional_00 … _20 (English) and {base}/tablak_teruleti_00 … _20 (Hungarian):
  "Népszámlálás 2011 — Területi adatok" / "Population Census 2011 — Regional data", 00 = Hungary,
  01 = Budapest, 02–20 = the 19 counties.
- **Table**: 1.1.2.3 "A népesség az állampolgárság országa és nemek szerint" / "Population by country of citizenship
  and sex", with the figures of the 2001 and 2011 censuses (number and distribution; the transform reads the
  "Összesen" / "Total" number column).
- **URLs**: `{base}/docs/tablak/teruleti/XX/XX_{table}.xls` (Hungarian), `{base}/docs/tables/regional/XX/XX_{table}_en.xls`
  (English), `{base}/tablak_teruleti_XX` (index page naming the territory), XX = 00 … 20.
- **Download date**: {date}
- **Licence**: {licence}. Small files, versioned.
- **Reference dates**: 1 February 2001 and 1 October 2011 (census days); territories of the census year (Csongrád megye was renamed Csongrád-Csanád in 2020;
  Balatonvilágos moved from Veszprém to Somogy after 2011, see the transform).
- **Use**: older citizenship figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_ksh_hungary_census2001_2011_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(5)
    raise AssertionError


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = []
    for xx in TERRITORIES:
        for name, url in [(f"index_{xx}.html", f"{BASE}/tablak_teruleti_{xx}"),
                          (f"hu_{xx}_{TABLE}.xls", f"{BASE}/docs/tablak/teruleti/{xx}/{xx}_{TABLE}.xls"),
                          (f"en_{xx}_{TABLE}.xls", f"{BASE}/docs/tables/regional/{xx}/{xx}_{TABLE}_en.xls")]:
            content = get(url)
            if name.endswith(".xls") and not content.startswith(b"\xd0\xcf\x11\xe0"):
                raise ValueError(f"{url}: not an xls file")
            (OUT_DIR / name).write_bytes(content)
            files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
            print(name, len(content), "bytes")
            time.sleep(0.5)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(base=BASE, table=TABLE, date=dt.date.today().isoformat(), licence=LICENCE,
                         files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
