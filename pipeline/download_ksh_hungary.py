"""Download the Hungarian 2022 census (Népszámlálás 2022) settlement data on ethnicity, mother tongue,
language spoken with family/friends and religion from the KSH census database API.

The census database (https://nepszamlalas2022.ksh.hu/adatbazis/) is a JavaScript application on top of a
small JSON API (SDMX-JSON structures + flat observations). This script saves, as-is:
  - the SDMX structure of dataflow WBS003 "Population data by settlement" (codelists with Hungarian and
    English labels, territorial hierarchy: country, regions = NUTS2, counties = NUTS3, districts, settlements);
  - one observation file per variable group of WBS003 for TIME_PERIOD 2022 and every territory:
    VALLAS_V1 (religion), EG (nationality / ethnic group), MT (mother tongue), FMF (language spoken with family
    members or friends); the group code itself is the total population.
to data/raw/magyarorszag/ksh_census2022/ with a SOURCE.md. ~25 MB of JSON → not versioned (.gitignore);
SHA-256 in SOURCE.md.

Usage: python download_ksh_hungary.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://nepszamlalas2022.ksh.hu/api"
DATAFLOW = "WBS003"
LICENCE = ("https://nepszamlalas2022.ksh.hu/felhasznalasi-feltetelek (KSH terms of use: all content of "
           "nepszamlalas2022.ksh.hu, including tables, is published under Creative Commons Attribution 4.0 "
           "International (CC BY 4.0); source to cite: \"Forrás: KSH / ksh.hu\")")
GROUPS = {   # group code -> (file stem, description); members are taken from the codelist (children of the group)
    "VALLAS_V1": "religion",
    "EG": "nationality (ethnic group)",
    "MT": "mother tongue",
    "FMF": "language spoken with family members or friends",
}
OUT_DIR = schema.RAW_DIR / "magyarorszag" / "ksh_census2022"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# KSH — Population Census 2022 (Népszámlálás 2022): settlement data on ethnicity, mother tongue, language used with family/friends and religion (Hungarian Central Statistical Office)

- **Page**: https://nepszamlalas2022.ksh.hu/adatbazis/ (census database, dataflow {dataflow} "A népesség adatai
  településenként" / "Population data by settlement"); the page is a JavaScript application that reads the JSON API
  below (endpoints taken from its `app.js`).
- **API version**: {version} (from {api}/version on the download date)
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: {licence}. Raw files **not versioned** because of their size (~25 MB); regenerate with the script.
- **Reference year**: 2022 (census reference date 1 October 2022; resident population).
- **Layout**:
  - `structure_{dataflow}.json`: SDMX-JSON 2.0 structure message. Codelist `CL_TERUL_GEO5` = territories
    (`HU` country; 4-character NUTS2 regions `HU11`…`HU33`; 5-character NUTS3 counties `HU110`…`HU333`;
    3-digit districts (járás, incl. the 23 Budapest districts); 5-digit KSH settlement codes = GISCO LAU
    `HU_<code>`), each with its `parent`. Codelist `CL_TEL_SZ_ADAT` = items with Hungarian (`hu`) and English
    (`en`) labels; a group code (`VALLAS_V1`, `EG`, `MT`, `FMF`) is the total population.
  - `{dataflow}_<group>.json`: list of observations `{{OBS_STATUS, OBS_VALUE, TIME_PERIOD, TERUL_GEO5,
    TEL_SZ_ADAT}}`; `OBS_STATUS` "Q" = "Hiányzó érték; kitörölték" (missing value; suppressed), with
    `OBS_VALUE` null (statistical disclosure control; the smallest published non-zero value is 3).
  - Religion (`VALLAS_V1`): one answer per person (voluntary question): Katolikus (of which római katolikus,
    görögkatolikus), Református, Evangélikus, Ortodox keresztény, Más keresztény felekezet, Izraelita, Más
    vallási közösséghez…, Vallási közösséghez… nem tartozó, Nem válaszolt; these add up to the total.
  - Nationality (`EG`), mother tongue (`MT`), language with family/friends (`FMF`): each person could give up to
    two answers (e.g. Hungarian and German), so the items add up to more than the population; `*_D` (domestic
    nationalities) and `*_GI` in MT/FMF (= Romani or Boyash, split into `*_GIR`/`*_GIB`) are subtotals.
- **Files** (not versioned):
{files}
- Transform: `pipeline/transform_ksh_hungary.py`.
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=900)
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    version = json.loads(get(f"{API}/version"))["version"]
    downloads = [(f"structure_{DATAFLOW}.json", f"{API}/structure/{DATAFLOW}/{version}")]
    structure = get(downloads[0][1])
    codelists = {cl["id"]: cl["codes"] for cl in json.loads(structure)["data"]["codelists"]}
    items = codelists["CL_TEL_SZ_ADAT"]
    for group in GROUPS:
        codes = [group] + [c["id"] for c in items if c.get("parent") == group
                           or any(p["id"] == c.get("parent") and p.get("parent") == group for p in items)]
        downloads.append((f"{DATAFLOW}_{group}.json",
                          f"{API}/dataflows/{DATAFLOW}/{version}/d/TIME_PERIOD:2022,TERUL_GEO5,"
                          f"TEL_SZ_ADAT:{'+'.join(codes)}"))
    urls, files = [], []
    for name, url in downloads:
        content = structure if name.startswith("structure_") else get(url)
        if not content.lstrip().startswith((b"{", b"[")):
            raise ValueError(f"{url}: not JSON")
        (OUT_DIR / name).write_bytes(content)
        sha = hashlib.sha256(content).hexdigest()
        urls.append(f"  - {url}")
        files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {sha})")
        print(name, len(content), "bytes", sha)
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(dataflow=DATAFLOW, version=version, api=API, urls="\n".join(urls),
                         date=dt.date.today().isoformat(), licence=LICENCE, files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
