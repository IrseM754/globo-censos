"""Download Slovenia's annual population statistics by country of citizenship (SiStat table 05E1008S, population on
1 January, from the Central Population Register) from the SURS PxWeb API (pxweb.stat.si, no key).

Newer than the Eurostat Census 2021 hub (QUESTIONS.md Q48: the newest official figure wins where it is published).
The table is published for the whole country only. Only the latest year is kept; sex = total; age = total; every
country of citizenship (and the continent subtotals, which the transform drops). Metadata and a JSON-stat 2 extract
in English and in Slovenian are saved as-is to data/raw/eslovenia/surs_register/ with a SOURCE.md (SHA-256
recorded). Licence CC BY 4.0 (as for the SURS census tables, download_surs.py), so the raw files are versioned.

Usage: python download_surs_register.py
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

API = "https://pxweb.stat.si/SiStatData/api/v1/{lang}/Data/{table}.px"
OUT_DIR = schema.RAW_DIR / "eslovenia" / "surs_register"
TABLE = "05E1008S"
YEAR_DIM = "LETO"
TOTAL_DIMS = ("SPOL", "STAROST")  # first value = total
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# SURS — population by country of citizenship, 1 January {year} (SiStat 05E1008S)

- **Table**: 05E1008S "Population by country of citizenship, 5-year age groups and sex, Slovenia, annually"
  (Slovenian: "Prebivalstvo po državi državljanstva, 5-letnih starostnih skupinah in spolu, Slovenija, letno").
- **API**: SURS SiStat PxWeb v1, {api}; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2).
- **Download date**: {date}
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference date**: 1 January {year} (table note: "As of 1. 1."; annual population statistics of SURS, based on
  the Central Population Register). Shown as "population register, 1 Jan {year}" (QUESTIONS.md Q11, Q48), never as
  a census.
- **Extract**: latest year only, sex = "Sex - TOTAL", age = "Age - TOTAL", every country of citizenship ("Only
  countries whose citizens are among the population of Slovenia are shown", table note) and the continent subtotals.
- **Files** (versioned; regenerate with `pipeline/download_surs_register.py`):
{files}
- **Variable used** (transform: `pipeline/transform_surs_slovenia_register.py`): country of citizenship ->
  `citizenship_country`, whole country (NUTS 0 SI). The continent subtotals (codes 1000-6000) are not categories;
  the countries add up exactly to the total (checked).
"""


def call(method: str, url: str, **kw) -> requests.Response:
    """Pace calls (PxWeb rate limit) and retry on 429."""
    for attempt in range(5):
        time.sleep(1.5)
        r = requests.request(method, url, headers=HEADERS, timeout=300, **kw)
        if r.status_code != 429:
            r.raise_for_status()
            return r
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    return r


def query_for(meta: dict) -> tuple[dict, str]:
    q, year = [], ""
    for v in meta["variables"]:
        if v["code"] == YEAR_DIM:
            year = v["values"][-1]
            values = [year]
        elif v["code"] in TOTAL_DIMS:
            values = v["values"][:1]
        else:
            values = v["values"]
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    if not year:
        raise ValueError("no year dimension")
    return {"query": q, "response": {"format": "json-stat2"}}, year


def save(path: Path, content: bytes, lines: list[str], url: str) -> None:
    path.write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
    print(path.name, len(content), "bytes")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    years = set()
    for lang in ("en", "sl"):
        url = API.format(lang=lang, table=TABLE)
        r = call("GET", url)
        save(OUT_DIR / f"{TABLE}.meta.{lang}.json", r.content, lines, url)
        query, year = query_for(json.loads(r.content.decode("utf-8-sig")))
        years.add(year)
        r = call("POST", url, json=query)
        save(OUT_DIR / f"{TABLE}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    if len(years) != 1:
        raise ValueError(f"en and sl metadata give different latest years: {years}")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|sl}", table=TABLE), year=years.pop(),
                         date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
