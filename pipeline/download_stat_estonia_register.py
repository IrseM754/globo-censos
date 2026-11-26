"""Download Estonia's annual population statistics (population on 1 January, based on the population register) from
the Statistics Estonia PxWeb API (andmed.stat.ee, no key):

  RV0222U  population by sex, ethnic nationality and county
  RV066    population by citizenship (country) and sex                 (whole country only)
  RV068    population by citizenship (9 items) and place of residence  (country, NUTS 3, counties, municipalities)
  RV069U   population by country of birth/citizenship (16 items), county, sex and age group

Newer than the 2021 census (QUESTIONS.md Q48/Q58: the newest official figure wins where it is published). Only the
latest year of each table is kept; sex = total; age group = total; every other dimension in full. Metadata and a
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
TABLES = ["RV0222U", "RV066", "RV068", "RV069U"]
YEAR_DIM = "Aasta"
# Dimensions reduced to their first value (the total), identified by their English text.
TOTAL_DIMS = {"Sex", "Age group"}  # first values = "Males and females", "Age groups total"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Statistics Estonia — population register statistics, 1 January {year} (RV0222U, RV066, RV068, RV069U)

- **Tables**:
  - RV0222U "Population by sex, ethnic nationality and county, 1 January" (Estonian: "Rahvastik soo, rahvuse ja
    maakonna järgi, 1. jaanuar").
  - RV066 "Population by citizenship and sex, 1 January" (whole country; 181 items: citizenship total, Estonian,
    foreign, groups by continent with their countries, undetermined, unknown).
  - RV068 "Population by citizenship and place of residence, 1 January" (9 items: Total, Estonia, EU country
    (excl. Estonia), Non-EU country with ..Russia, ..Ukraine, ..Belarus, Not specified, Country unknown; whole
    country, settlement regions, the 5 regions = NUTS 3, the 15 counties, the 79 municipalities and their parts).
  - RV069U "Population by country of birth/citizenship, county, sex and age group, 1 January" (16 items: Total,
    Estonia, EU country (excl. Estonia) with 4 countries, Non-EU country with 6 countries, Not specified, Country
    unknown; whole country, the 15 counties and "County unknown").
- **API**: Statistics Estonia PxWeb, {api}; English (`en`) and Estonian (`et`).
- **Download date**: {date}
- **Licence**: Creative Commons BY-SA 4.0 — "Statistics Estonia's open data can be shared under Creative Commons (CC)
  licence BY-SA 4.0" (statement on https://andmed.stat.ee/en/stat). Source cited as: Statistics Estonia, population
  statistics. Derived data from this source are shared under the same licence.
- **Reference date**: 1 January {year} (annual population figures of Statistics Estonia, compiled from the
  population register). Shown as "population register, 1 Jan {year}" (QUESTIONS.md Q11, Q48), never as a census.
- **Extract**: latest year of each table only, sex = "Males and females", age group = "Age groups total", every
  other dimension in full (all places of residence, counties, citizenships, countries).
- **Files** (versioned; regenerate with `pipeline/download_stat_estonia_register.py`):
{files}
- **Variables used** (transform: `pipeline/transform_stat_estonia_register.py`):
  - RV0222U ethnic nationality -> `ethnicity`, whole country (NUTS 0 EE and NUTS 2 EE00) and the 15 counties
    (`EE_<EHAK county code>`, `data/boundaries/EHAK2017.*`). The item "Other ethnic nationalities" is the sum of the
    eleven nationalities listed under it plus the ones not listed: the listed ones are used and the rest is the
    explicit residual "Other ethnic nationalities (not listed separately)" = "Other ethnic nationalities" - sum of
    the listed ones (difference of published figures). The municipalities and the NUTS 3 regions keep the 2021
    census (the table is published by county only).
  - RV066 citizenship by country -> `citizenship_country`, whole country only (NUTS 0 EE, NUTS 2 EE00). The
    continent groups and "Foreign citizenship" are not categories: the countries are, plus, where the countries
    listed under a group add up to less than it, the residual "<group> (not listed separately)" (difference of
    published figures).
  - RV068 citizenship -> `citizenship`, whole country, NUTS 3, counties and municipalities (LAU 2024): Estonia,
    EU country, Russia, Ukraine, Belarus, the residual "Non-EU country (not listed separately)" = Non-EU
    country - Russia - Ukraine - Belarus, Not specified, Country unknown. Replaces the census citizenship status.
  - RV069U country of birth -> `country_of_birth`, whole country and the 15 counties, with the same residual rule
    inside "EU country (excl. Estonia)" and "Non-EU country". Replaces the census country of birth by county.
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


def query_for(meta: dict, total_codes: set[str]) -> tuple[dict, str]:
    q, year = [], ""
    for v in meta["variables"]:
        if v["code"] == YEAR_DIM:
            year = v["values"][-1]
            values = [year]
        elif v["code"] in total_codes:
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
    for table in TABLES:
        total_codes: set[str] = set()
        table_years = set()
        for lang in ("en", "et"):
            url = API.format(lang=lang, table=table)
            r = call("GET", url)
            save(OUT_DIR / f"{table}.meta.{lang}.json", r.content, lines, url)
            meta = json.loads(r.content.decode("utf-8-sig"))
            if lang == "en":
                total_codes = {v["code"] for v in meta["variables"] if v["text"] in TOTAL_DIMS}
            query, year = query_for(meta, total_codes)
            table_years.add(year)
            r = call("POST", url, json=query)
            save(OUT_DIR / f"{table}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
        if len(table_years) != 1:
            raise ValueError(f"{table}: en and et metadata give different latest years: {table_years}")
        years |= table_years
    if len(years) != 1:
        raise ValueError(f"the tables have different latest years: {years}")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|et}", table="<table>"), year=years.pop(),
                         date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
