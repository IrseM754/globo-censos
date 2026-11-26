"""Download Norway's population by citizenship at 1 January (SSB, table 11366), newest year.

Newest official figures for Norway (QUESTIONS.md Q58): the population register as published by Statistics Norway
(SSB), StatBank table 11366 "Population, by citizenship (M)" (the country, counties and municipalities; every
citizenship, Norwegian included), PxWeb API v0 (no key), English edition, newest year only.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ssb_norway.py
Writes data/raw/norge/ssb/11366.meta.json (variable lists) and 11366.json (json-stat2 answer) + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "norge" / "ssb"
API = "https://data.ssb.no/api/v0/en/table"
TABLE = "11366"

SOURCE_MD = """# SSB (Statistics Norway) — population by citizenship, 1 January {year}

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank.
- **Table**: 11366 — Population, by citizenship (M) (https://www.ssb.no/en/statbank/table/11366/)
- **API**: PxWeb v0, {api}/{table} (POST query, json-stat2), English edition.
- **Selection**: every region (the whole country, counties, municipalities, including historical codes), every
  citizenship, contents "Persons", year {year} (newest year on the download date).
- **Download date**: {today}
- **Reference date**: 1 January {year} (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Files** (SHA-256):
{files}
"""


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = requests.get(f"{API}/{TABLE}", timeout=120).json()
    files = [write(OUT / f"{TABLE}.meta.json", meta)]
    year = max(next(v for v in meta["variables"] if v["code"] == "Tid")["values"])
    query = [{"code": "Region", "selection": {"filter": "all", "values": ["*"]}},
             {"code": "Statsborg", "selection": {"filter": "all", "values": ["*"]}},
             {"code": "ContentsCode", "selection": {"filter": "item", "values": ["Personer1"]}},
             {"code": "Tid", "selection": {"filter": "item", "values": [year]}}]
    r = requests.post(f"{API}/{TABLE}", json={"query": query, "response": {"format": "json-stat2"}}, timeout=600)
    r.raise_for_status()
    files.append(write(OUT / f"{TABLE}.json", r.json()))
    print(f"{TABLE}: {year}, {len(r.json()['value'])} cells")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(year=year, api=API, table=TABLE, today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
