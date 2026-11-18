"""Download Latvia's population-register statistics by municipality (Official Statistics Portal, Central
Statistical Bureau of Latvia, PxWeb API data.stat.gov.lv, no key) for the latest reference date.

QUESTIONS.md Q11 = A: Latvia's ethnicity, citizenship and country of birth come from the population
register, published every 1 January (the register-based 2021 census has no separate tables for them and
none for language or religion). For each table: the metadata and a JSON-stat 2 extract (every territorial
unit, the latest year, sex = total, unit = number, every category) in English and in Latvian.
Saved as-is to data/raw/latvija/csp_register/ with a SOURCE.md (SHA-256 recorded). No reuse licence found
on the portal (CLAUDE.md, QUESTIONS.md Q17): raw files not versioned; regenerate with this script.

Usage: python download_csp_latvia.py [year]      (default: latest year of each table)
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

API = "https://data.stat.gov.lv/api/v1/{lang}/OSP_PUB/POP/IR/{path}"
OUT_DIR = schema.RAW_DIR / "latvija" / "csp_register"
TABLES = {
    "IRE031": "IRE/IRE031",  # ethnicity, regions / State cities / municipalities
    "IRV031": "IRV/IRV031",  # citizenship, regions ... towns, neighbourhoods
    "IRV071": "IRV/IRV071",  # country of birth, regions ... towns, neighbourhoods
}
# Dimension code -> fixed value (first item = total or number).
FIXED = {"SEX": "T", "ContentsCode": None}  # None = first value
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — population register statistics

- **API**: PxWeb, {api}; English (`en`) and Latvian (`lv`).
- **Download date**: {date}
- **Reference date**: 1 January {year} (population at the beginning of the year; statistics based on the population
  register). Shown as "population register, 1 Jan {year}" (QUESTIONS.md Q11), never as a census.
- **Licence**: no reuse licence found on the portal (the terms page is rendered client-side and no licence statement
  could be retrieved; QUESTIONS.md Q17). Figures are shown citing the source: Official Statistics Portal of Latvia,
  Central Statistical Bureau. **Raw files not versioned** (CLAUDE.md): regenerate with
  `pipeline/download_csp_latvia.py`.
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with every
  territorial unit, year {year}, sex = total, unit = number):
{files}
- **Variables used** (transform: `pipeline/transform_csp_latvia.py`):
  - IRE031 ethnicity -> `ethnicity` (9 named ethnicities + "Other ethnicities, including not selected and not
    indicated ethnicity", as published)
  - IRV031 citizenship -> `citizenship` (citizens of Latvia / non-citizens of Latvia / citizens of EU-27 countries
    excluding Latvia / other citizenship)
  - IRV071 country of birth -> `country_of_birth`. The published items are nested: Latvia + born abroad; born abroad =
    EU-27 (excl. Latvia) + other countries (excl. EU-27); the latter = United Kingdom + CIS + other countries; the
    remaining items (Lithuania, Estonia, Germany within the EU; Russia, Belarus within the CIS; Ukraine within "other
    countries") are partial breakdowns, not a partition, and are not used. Each region uses the finest complete
    partition published for it: Latvia, EU-27 excl. Latvia, United Kingdom, CIS, other countries; where any of the
    last three is suppressed ("…"), Latvia, EU-27 excl. Latvia, other countries (excl. EU-27).
- **Geography**: Latvia -> NUTS0 LV and NUTS2 LV00 (same territory); the statistical regions valid from 1 January
  2024 (LV00A Riga, LV00B Kurzeme, LV00C Vidzeme, LV009 Zemgale, LV005 Latgale = NUTS 2024 NUTS3 codes); the 7 State
  cities and the municipalities -> GISCO LAU 2024 (`LV_<code>`). Madona municipality was merged with Varakļāni
  municipality on 1 July 2025 (the {year} table gives "Madona municipality (from 01.07.2025.)"); LAU 2024 still has
  both units, so they are 'no data' at municipality level (QUESTIONS.md Q17). Towns, neighbourhoods and the
  State cities inside municipalities (Jēkabpils, Ogre, Valmiera) are not used.
"""


def query_for(meta: dict, year: str | None) -> tuple[dict, str]:
    q = []
    chosen = None
    for v in meta["variables"]:
        code = v["code"]
        if code == "TIME":
            chosen = year or v["values"][-1]
            values = [chosen]
        elif code in FIXED:
            values = [FIXED[code] or v["values"][0]]
        else:
            values = v["values"]
        q.append({"code": code, "selection": {"filter": "item", "values": values}})
    return {"query": q, "response": {"format": "json-stat2"}}, chosen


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


def save(path: Path, content: bytes, lines: list[str], url: str) -> None:
    path.write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
    print(path.name, len(content), "bytes")


def main(argv: list[str]) -> int:
    year = argv[0] if argv else None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    years = set()
    for tid, path in TABLES.items():
        query = None
        for lang in ("en", "lv"):
            url = API.format(lang=lang, path=path)
            r = call("GET", url)
            save(OUT_DIR / f"{tid}.meta.{lang}.json", r.content, lines, url)
            if query is None:  # codes are language-independent
                query, chosen = query_for(json.loads(r.content.decode("utf-8-sig")), year)
                years.add(chosen)
            r = call("POST", url, json=query)
            save(OUT_DIR / f"{tid}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    if len(years) != 1:
        raise SystemExit(f"tables end in different years: {sorted(years)}; pass a year")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|lv}", path="<folder>/<table>"),
                         date=dt.date.today().isoformat(), year=years.pop(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
