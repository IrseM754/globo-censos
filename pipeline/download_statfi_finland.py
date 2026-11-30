"""Download Finland's population structure statistics (population register, 31 December) from the Statistics Finland
StatFin PxWeb API (no key): language, citizenship and country of birth by municipality, language by region, and
religious community for the whole country.

Saved as-is to data/raw/suomi/statfi_vaerak/ with a SOURCE.md (SHA-256 recorded). Licence: Statistics Finland's open
data are under CC BY 4.0 (terms of use page), so the raw files are versioned.

Usage: python download_statfi_finland.py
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

API = "https://pxdata.stat.fi/PxWeb/api/v1/{lang}/StatFin/vaerak/{table}.px"
TERMS = "https://stat.fi/en/about-us/get-to-know-statistics-finland/legislation/terms-of-use"
OUT_DIR = schema.RAW_DIR / "suomi" / "statfi_vaerak"
HEADERS = {"User-Agent": "census-globe-pipeline"}
YEAR_DIM = "timeperiod_y"
# table -> dimensions requested in full (every other dimension except the year is fixed to its total "SSS")
TABLES = {
    "11rm": ("alue_23_20260101", "kieli_15_20180102"),      # language by municipality
    "11rl": ("alue_23_20260101", "kieli_15_20180102"),      # language by region
    "11rh": ("alue_23_20260101", "valtio_19_20190101"),     # citizenship by municipality
    "11rq": ("alue_23_20260101", "valtio_19_20190101"),     # country of birth by municipality
    "11rv": ("alue_23_20260101", "valtio_19_20190101"),     # origin and background country by municipality
    "11rx": ("uskontokunta_10_20190101",),                  # religious community, whole country
}
TOTAL = "SSS"
# Population by municipality on 31 Dec 2023 (= municipalities of LAU 2024) in two regional divisions.
BOUNDARY_CHECK = {"11re": ("alue_23_20260101",),     # regional division of the tables (1 Jan 2026)
                  "11rf": ("kunta_85_20190101",)}    # regional division of each reference year
LAU_CHECK_YEAR = "2023"

SOURCE_MD = """# Statistics Finland — Population structure (vaerak): population on 31 December by language, citizenship, country of birth and religious community

- **API**: Statistics Finland StatFin PxWeb, {api}; English (`en`) data and metadata, Finnish (`fi`) metadata kept for
  the Finnish labels.
- **Tables** (year = {year}, sex = total, age = total; every other dimension in full, JSON-stat 2; `11re`/`11rf`:
  total population by municipality on 31 Dec 2023 in the 2026 division and in that year's own division, used to
  find the municipalities changed by mergers since the LAU 2024 reference date):
{tables}
- **Download date**: {date}
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0), per Statistics Finland's terms of use
  ({terms}). Source to cite: Statistics Finland, Population structure. Raw files versioned.
- **Reference year**: {year} (population on 31 December {year}; register-based full count, Population Information
  System, not a sample). Regional division of 1 January 2026.
- **Confidentiality**: language by municipality, citizenship and country of birth cells with fewer than 10 persons
  (language) or small counts are published as "..." (null value in JSON-stat).
- **Files**:
{files}
- Transform: `pipeline/transform_statfi_finland.py`.
"""


def save(name: str, content: bytes, files: list[str]) -> None:
    (OUT_DIR / name).write_bytes(content)
    files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
    print(name, len(content), "bytes")


def post(url: str, body: bytes) -> bytes:
    for attempt in range(4):
        r = requests.post(url, headers=HEADERS, timeout=600, data=body)
        if r.status_code == 429 and attempt < 3:
            time.sleep(30 * 2 ** attempt)
            continue
        r.raise_for_status()
        return r.content
    raise RuntimeError("unreachable")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files: list[str] = []
    meta = {}
    for table in TABLES:
        for lang in ("en", "fi"):
            r = requests.get(API.format(lang=lang, table=table), headers=HEADERS, timeout=120)
            r.raise_for_status()
            if lang == "en":
                meta[table] = r.json()
            save(f"{table}.meta.{lang}.json", r.content, files)
            time.sleep(1)
    # Latest year present in every table.
    years = set.intersection(*({v for var in m["variables"] if var["code"] == YEAR_DIM for v in var["values"]}
                               for m in meta.values()))
    year = max(years)
    tables = []

    def extract(table: str, full: tuple, year: str) -> None:
        query = []
        for var in meta[table]["variables"]:
            code = var["code"]
            if code == YEAR_DIM:
                sel = {"filter": "item", "values": [year]}
            elif code in full or len(var["values"]) == 1:
                sel = {"filter": "all", "values": ["*"]}
            elif TOTAL in var["values"]:
                sel = {"filter": "item", "values": [TOTAL]}
            else:
                raise ValueError(f"{table}: no total for {code}")
            query.append({"code": code, "selection": sel})
        body = json.dumps({"query": query, "response": {"format": "json-stat2"}}).encode("utf-8")
        content = post(API.format(lang="en", table=table), body)
        js = json.loads(content)
        expected = 1
        for code in full:
            expected *= len(next(v for v in meta[table]["variables"] if v["code"] == code)["values"])
        if js.get("class") != "dataset" or len(js["value"]) != expected:
            raise ValueError(f"{table}: unexpected extract")
        save(f"{table}.{year}.json", content, files)
        tables.append(f"  - `{table}` year {year}: {js['label']}")
        time.sleep(2)

    for table, full in TABLES.items():
        extract(table, full, year)
    # Municipal boundary check: population on 31 Dec of the year before the LAU 2024 reference date, by the
    # municipalities of that year (11rf) and by those of the table's regional division (11re).
    for table, full in BOUNDARY_CHECK.items():
        r = requests.get(API.format(lang="en", table=table), headers=HEADERS, timeout=120)
        r.raise_for_status()
        meta[table] = r.json()
        save(f"{table}.meta.en.json", r.content, files)
        extract(table, full, LAU_CHECK_YEAR)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{lang}", table="<table>"), tables="\n".join(tables), year=year,
                         date=dt.date.today().isoformat(), terms=TERMS, files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
