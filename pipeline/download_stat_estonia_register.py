"""Download Estonia's annual population statistics by ethnic nationality and county (table RV0222U, population on
1 January, based on the population register) from the Statistics Estonia PxWeb API (andmed.stat.ee, no key).

Newer than the 2021 census (QUESTIONS.md Q48: the newest official figure wins where it is published). Only the
latest year of the table is kept; sex = total; every county and every ethnic nationality. Metadata and a
JSON-stat 2 extract in English and in Estonian are saved as-is to data/raw/estonia/stat_register/ with a SOURCE.md
(SHA-256 recorded). Licence CC BY-SA 4.0 (stated on the database pages), so the raw files are versioned.

Usage: python download_stat_estonia_register.py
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

API = "https://andmed.stat.ee/api/v1/{lang}/stat/{table}"
OUT_DIR = schema.RAW_DIR / "estonia" / "stat_register"
TABLE = "RV0222U"
YEAR_DIM = "Aasta"
SEX_DIM = "Sugu"  # first value = males and females
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Statistics Estonia — population by ethnic nationality and county, 1 January {year} (RV0222U)

- **Table**: RV0222U "Population by sex, ethnic nationality and county, 1 January" (Estonian: "Rahvastik soo,
  rahvuse ja maakonna järgi, 1. jaanuar").
- **API**: Statistics Estonia PxWeb, {api}; English (`en`) and Estonian (`et`).
- **Download date**: {date}
- **Licence**: Creative Commons BY-SA 4.0 — "Statistics Estonia's open data can be shared under Creative Commons (CC)
  licence BY-SA 4.0" (statement on https://andmed.stat.ee/en/stat). Source cited as: Statistics Estonia, population
  statistics. Derived data from this source are shared under the same licence.
- **Reference date**: 1 January {year} (annual population figures of Statistics Estonia, compiled from the
  population register). Shown as "population register, 1 Jan {year}" (QUESTIONS.md Q11, Q48), never as a census.
- **Extract**: latest year only, sex = "Males and females", every county (including the sub-items Tallinn and Tartu
  city and "County unknown") and every ethnic nationality.
- **Files** (versioned; regenerate with `pipeline/download_stat_estonia_register.py`):
{files}
- **Variable used** (transform: `pipeline/transform_stat_estonia_register.py`): ethnic nationality -> `ethnicity`,
  whole country (NUTS 0 EE and NUTS 2 EE00) and the 15 counties (`EE_<EHAK county code>`, `data/boundaries/EHAK2017.*`).
  The item "Other ethnic nationalities" is the sum of the eleven nationalities listed under it plus the ones not
  listed: the listed ones are used and the rest is the explicit residual "Other ethnic nationalities (not listed
  separately)" = "Other ethnic nationalities" - sum of the listed ones (difference of published figures).
  The municipalities and the NUTS 3 regions keep the 2021 census (the register table is published by county only).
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
        elif v["code"] == SEX_DIM:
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
    for lang in ("en", "et"):
        url = API.format(lang=lang, table=TABLE)
        r = call("GET", url)
        save(OUT_DIR / f"{TABLE}.meta.{lang}.json", r.content, lines, url)
        query, year = query_for(json.loads(r.content.decode("utf-8-sig")))
        years.add(year)
        r = call("POST", url, json=query)
        save(OUT_DIR / f"{TABLE}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    if len(years) != 1:
        raise ValueError(f"en and et metadata give different latest years: {years}")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|et}", table=TABLE), year=years.pop(),
                         date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
