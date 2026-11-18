"""Download North Macedonia 2021 census tables from the MakStat PxWeb API (State Statistical Office, no key).

For each table: the metadata and a JSON-stat 2 extract (every municipality incl. the Republic row,
sex = total, age group = total, every category) in English and in Macedonian. Saved as-is to
data/raw/severna_makedonija/makstat_census2021/ with a SOURCE.md (SHA-256 recorded). Not versioned (no clear reuse licence; CLAUDE.md, QUESTIONS.md Q15): regenerate with this script.

Usage: python download_makstat_north_macedonia.py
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

API = "https://makstat.stat.gov.mk/PXWeb/api/v1/{lang}/MakStat/Popisi/Popis2021/"
OUT_DIR = schema.RAW_DIR / "severna_makedonija" / "makstat_census2021"
POP = "NaselenieVkupno/NaseleniePopis2021/"
# table id -> path under API
TABLES = {
    "T1008P21": POP + "EtnoKulturniKarakteristiki/T1008P21.px",  # ethnic affiliation, by municipality
    "T1012P21": POP + "EtnoKulturniKarakteristiki/T1012P21.px",  # religious affiliation, by municipality
    "T1015P21": POP + "EtnoKulturniKarakteristiki/T1015P21.px",  # mother tongue, by municipality
    "T1016P21": "NaselenieSet/T1016P21.px",                       # language usually spoken in the household (country)
    "T1021P21": POP + "Drzavjanstvo/T1021P21.px",                 # citizenship, by municipality
    "T1059P21": POP + "Demografija/T1059P21.px",                  # place of birth, by municipality
}
# Dimensions fixed to their total (first value, "... - TOTAL"); identified by their English label.
TOTAL_DIMS = ("Sex", "Age group")
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# MakStat — Census of Population, Households and Dwellings 2021 (State Statistical Office of the Republic of North Macedonia)

- **API**: MakStat PxWeb, {api} (database "Population Census 2021"); English (`en`) and Macedonian (`mk`).
- **Download date**: {date}
- **Raw files not versioned** (no reuse licence found; QUESTIONS.md Q15, CLAUDE.md): regenerate with
  `pipeline/download_makstat_north_macedonia.py`. Only aggregated figures are shown, citing the SSO.
- **Licence**: SSO terms of use — see QUESTIONS.md Q15 (to be confirmed). Source cited as: State Statistical Office
  of the Republic of North Macedonia, Census of Population, Households and Dwellings 2021.
- **Reference year**: 2021 (census reference date 31 August 2021).
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with
  sex = total and age group = total; regenerate with `pipeline/download_makstat_north_macedonia.py`):
{files}
- **Variables used** (transform: `pipeline/transform_makstat_north_macedonia.py`):
  - T1008P21 ethnic affiliation -> `ethnicity`
  - T1012P21 religious affiliation -> `religion`
  - T1015P21 mother tongue -> `mother_tongue`
  - T1016P21 language usually spoken in the household -> `language_at_home` (country level only)
  - T1021P21 citizenship (status) -> `citizenship`
  - T1059P21 place of birth -> `place_of_birth` (born in North Macedonia / another country / unknown; the three
    sub-items of "born in the Republic of North Macedonia" are a breakdown of that item and are not used)
- **Note**: the 2021 census includes the category "Persons for whom data are taken from administrative sources"
  (residents not enumerated in the field, counted from registers, without ethno-cultural data); it is kept as published.
- **Geography**: the tables give the Republic, the City of Skopje and the 80 municipalities; there is no statistical
  region (NUTS 3) breakdown. The Republic row is used for NUTS0 MK and NUTS2 MK00 (same territory). The 8 statistical
  regions (NUTS3 MK001-MK008) are **aggregated from the 80 municipalities** (exact sums of published counts): each
  municipality is matched by its Macedonian name to its GISCO LAU 2024 unit and assigned to its region with Eurostat's
  official LAU 2024 -> NUTS 2024 correspondence (`data/boundaries/LAU2024.nuts2024.csv`); the City of Skopje row
  (aggregate of 10 municipalities) is not used. T1016P21 is country-only, so it has no regional data (QUESTIONS.md Q15 = C).
"""


def query_for(meta: dict) -> dict:
    q = []
    for v in meta["variables"]:
        values = v["values"][:1] if v["text"].strip() in TOTAL_DIMS else v["values"]
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    return {"query": q, "response": {"format": "json-stat2"}}


def call(method: str, url: str, **kw) -> requests.Response:
    """PxWeb allows ~10 calls per 10 s: pace calls and retry on 429."""
    for attempt in range(5):
        time.sleep(1.5)
        r = requests.request(method, url, headers=HEADERS, timeout=300, **kw)
        if r.status_code != 429:
            r.raise_for_status()
            return r
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    return r


def save(path: Path, content: bytes, lines: list[str], url: str) -> None:
    path.write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
    print(path.name, len(content), "bytes")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for tid, path in TABLES.items():
        meta_en = None
        for lang in ("en", "mk"):
            url = API.format(lang=lang) + path
            r = call("GET", url)
            save(OUT_DIR / f"{tid}.meta.{lang}.json", r.content, lines, url)
            meta = json.loads(r.content.decode("utf-8-sig"))
            meta_en = meta_en or meta
            # The query is built from the English metadata (codes are language-independent).
            r = call("POST", url, json=query_for(meta_en))
            save(OUT_DIR / f"{tid}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|mk}"), date=dt.date.today().isoformat(),
                         files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
