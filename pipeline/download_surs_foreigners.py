"""Download Slovenia's foreigners by group of citizenship per region (SiStat tables 05E1018S, statistical regions,
and 05E1014S, cohesion regions; population on 1 January, from the Central Population Register) from the SURS PxWeb
API (pxweb.stat.si, no key).

Newest official citizenship figures by region for Slovenia (PROGRESS.md Phase 0c; QUESTIONS.md Q53, answered by the
Q58 rule for foreigners-only registers): FOREIGN RESIDENTS ONLY, in the 3 groups SURS publishes (Former Yugoslavia,
European Union, Other countries). Slovenian citizens are not in these tables and are never derived from another
source (Q58.3). Only the latest year is kept; measure = number; sex = total; every region and group (and the
totals, which the transform uses for checking). Metadata and a JSON-stat 2 extract in English and in Slovenian are
saved as-is to data/raw/eslovenia/surs_foreigners/ with a SOURCE.md (SHA-256 recorded). Licence CC BY 4.0 (as for
the other SURS tables), so the raw files are versioned.

Usage: python download_surs_foreigners.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_surs_register import API, call  # noqa: E402

OUT_DIR = schema.RAW_DIR / "eslovenia" / "surs_foreigners"
TABLES = {
    "05E1018S": "Foreigners by groups of citizenship, statistical regions, Slovenia, annually",
    "05E1014S": "Foreigners by groups of citizenship, cohesion regions, Slovenia, annually",
}
YEAR_DIM = "LETO"
FIXED = {"MERITVE": "1", "SPOL": "0"}   # measure = Number, sex = total

SOURCE_MD = """# SURS — foreigners by groups of citizenship, statistical and cohesion regions, 1 January {year}

- **Tables**: 05E1018S "Foreigners by groups of citizenship, statistical regions, Slovenia, annually"
  (Slovenian: "Tujci po skupinah državljanstev, statistične regije, Slovenija, letno") and 05E1014S "Foreigners by
  groups of citizenship, cohesion regions, Slovenia, annually" ("Tujci po skupinah državljanstev, kohezijske
  regije, Slovenija, letno").
- **API**: SURS SiStat PxWeb v1, {api}; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2).
- **Download date**: {date}
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference date**: 1 January {year} (annual population statistics of SURS, based on the Central Population
  Register). Shown as "population register, 1 Jan {year}, foreign residents only" (QUESTIONS.md Q11, Q58), never as
  a census.
- **Coverage**: FOREIGN RESIDENTS ONLY (persons without Slovenian citizenship); Slovenian citizens are not in these
  tables and are never derived from another source (Q58.3).
- **Extract**: latest year only, measure = "Number", sex = "Sex - TOTAL", every region (Slovenia, the 12 statistical
  regions = NUTS 3, the 2 cohesion regions = NUTS 2) and every group of citizenship as published (Former Yugoslavia,
  European Union, Other countries) with the total "Foreigners - TOTAL".
- **Files** (versioned; regenerate with `pipeline/download_surs_foreigners.py`):
{files}
- **Variable used** (transform: `pipeline/transform_surs_slovenia_foreigners.py`): group of citizenship ->
  `foreign_citizenship_country` (foreign residents only), Slovenia (NUTS 0), cohesion regions (NUTS 2), statistical
  regions (NUTS 3). The groups add up exactly to the published total (checked).
"""


def query_for(meta: dict) -> tuple[dict, str]:
    q, year = [], ""
    for v in meta["variables"]:
        if v["code"] == YEAR_DIM:
            year = v["values"][-1]
            values = [year]
        elif v["code"] in FIXED:
            if FIXED[v["code"]] not in v["values"]:
                raise ValueError(f"{v['code']}: value {FIXED[v['code']]} missing")
            values = [FIXED[v["code"]]]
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
        for lang in ("en", "sl"):
            url = API.format(lang=lang, table=table)
            r = call("GET", url)
            save(OUT_DIR / f"{table}.meta.{lang}.json", r.content, lines, url)
            query, year = query_for(json.loads(r.content.decode("utf-8-sig")))
            years.add(year)
            r = call("POST", url, json=query)
            save(OUT_DIR / f"{table}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    if len(years) != 1:
        raise ValueError(f"tables or languages give different latest years: {years}")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|sl}", table="{05E1018S|05E1014S}"), year=years.pop(),
                         date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
