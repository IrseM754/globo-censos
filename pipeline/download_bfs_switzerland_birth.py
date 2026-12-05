r"""Download Switzerland's permanent resident population by canton and country of birth (STATPOP, FSO/BFS), newest
year, from the FSO PxWeb API (no key).

Newest official figures by country of birth (QUESTIONS.md Q58): the commune table (download_bfs_switzerland.py)
only tells Switzerland from abroad, so the countries come from table px-x-0103010000_425 "Permanent and non permanent
resident population by Year, Population type, Canton, Sex, Marital status, Citizenship and Country of birth" (the
table of the newest year; the multi-year table px-x-0103010000_499 answers too slowly): Switzerland and the 26
cantons, every country of birth, permanent resident population, citizenship, sex and marital status = totals.

Raw files are NOT versioned (same terms as download_bfs_switzerland.py: no terms stated for the PxWeb table itself);
regenerate with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_bfs_switzerland_birth.py
Writes data/raw/switzerland/bfs_statpop_birth/{<table>.meta.{en,de}.json, birth.json, SOURCE.md}.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_bfs_switzerland as base  # noqa: E402  (same API, headers, retries and file helper)

TABLE = "px-x-0103010000_425"
OUT_DIR = schema.RAW_DIR / "switzerland" / "bfs_statpop_birth"
DIMS = {"Jahr", "Kanton", "Bevölkerungstyp", "Staatsangehörigkeit", "Geburtsstaat", "Geschlecht", "Zivilstand"}

SOURCE_MD = """# FSO — STATPOP: permanent resident population by canton and country of birth, 31 December {year}

- **API**: FSO PxWeb, {api} (table `{table}`, "Permanent and non permanent resident population by Year,
  Population type, Canton, Sex, Marital status, Citizenship and Country of birth"); data and labels in English (`en`), German (`de`)
  metadata kept for the original category names.
- **Download date**: {date}
- **Licence / terms**: FSO terms of use; the FSO's published data tables carry the code OPEN-BY ("Open use. Must
  provide the source"), but the PxWeb table itself states no terms. Source to cite: Federal Statistical Office
  (FSO), Population and Households Statistics (STATPOP). Raw files are not versioned (regenerate with
  `pipeline/download_bfs_switzerland_birth.py`).
- **Reference year**: {year}, the newest in the table on the download date (permanent resident population on
  31 December {year}; register-based, not a sample).
- **Extract** (`birth.json`, JSON-stat 2): year = {year}, population type = permanent resident population,
  citizenship = total, sex = total, marital status = total, every canton row (Switzerland, the 26 cantons, "No indication") and every
  country of birth (total, Switzerland, each country, "Not attributable according to current borders",
  "No indication").
- **Files**:
{files}
- Transform: `pipeline/transform_bfs_switzerland_birth.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base.OUT_DIR = OUT_DIR                     # base.save writes there
    files: list[str] = []
    url = base.API.format(lang="en", table=TABLE)
    meta = {}
    for lang in ("en", "de"):
        r = requests.get(base.API.format(lang=lang, table=TABLE), headers=base.HEADERS, timeout=300)
        r.raise_for_status()
        meta[lang] = r.json()
        base.save(f"{TABLE}.meta.{lang}.json", r.content, files)
        time.sleep(1)
    dims = {v["code"]: v for v in meta["en"]["variables"]}
    if set(dims) != DIMS:
        raise ValueError(f"unexpected table layout: {list(dims)}")
    year = max(dims["Jahr"]["values"])
    query = [{"code": "Jahr", "selection": {"filter": "item", "values": [year]}},
             {"code": "Kanton", "selection": {"filter": "item", "values": dims["Kanton"]["values"]}},
             {"code": "Bevölkerungstyp", "selection": {"filter": "item", "values": [base.PERMANENT]}},
             {"code": "Staatsangehörigkeit", "selection": {"filter": "item", "values": [base.TOTAL]}},
             {"code": "Geburtsstaat", "selection": {"filter": "item", "values": dims["Geburtsstaat"]["values"]}},
             {"code": "Geschlecht", "selection": {"filter": "item", "values": [base.TOTAL]}},
             {"code": "Zivilstand", "selection": {"filter": "item", "values": [base.TOTAL]}}]
    body = json.dumps({"query": query, "response": {"format": "json-stat2"}}).encode("utf-8")
    content = base.post(url, body)
    js = json.loads(content)
    expected = len(dims["Kanton"]["values"]) * len(dims["Geburtsstaat"]["values"])
    if js.get("class") != "dataset" or len(js["value"]) != expected:
        raise ValueError(f"unexpected answer: {len(js.get('value', []))} cells, expected {expected}")
    base.save("birth.json", content, files)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        api=url, table=TABLE, year=year, date=dt.date.today().isoformat(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
