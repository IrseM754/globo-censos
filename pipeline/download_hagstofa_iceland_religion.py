"""Download Iceland's population by religious and life stance organisation (Statistics Iceland), newest 1 January.

Newest official figure for religion in Iceland (QUESTIONS.md Q58): membership of registered religious and life stance
organisations as recorded in the National Registry, published by Statistics Iceland (Hagstofa Íslands) in its PxWeb
database, API v1 (no key), English edition: table MAN10001 "Populations by religious and life stance organizations",
whole country only (Statistics Iceland publishes no regional breakdown of this table), newest year, total of the
population (all sexes and ages).

Usage:  .venv\\Scripts\\python.exe pipeline/download_hagstofa_iceland_religion.py
Writes data/raw/island/hagstofa_religion/MAN10001.meta.json and MAN10001.json (json-stat2) + SOURCE.md.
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

OUT = schema.RAW_DIR / "island" / "hagstofa_religion"
URL = "https://px.hagstofa.is/pxen/api/v1/en/Samfelag/menning/5_trufelog/trufelog/MAN10001.px"
TOTAL_POPULATION = "0"   # "Skipting" item "Total" (the other items are sexes, age groups, percent, fee payers)

SOURCE_MD = """# Statistics Iceland — MAN10001: population by religious and life stance organisations, 1 January {year}

- **Publisher**: Hagstofa Íslands (Statistics Iceland), PxWeb database, English edition.
- **Table**: MAN10001 — Populations by religious and life stance organizations 1998-{year}
  (https://px.hagstofa.is/pxen/pxweb/en/Samfelag/Samfelag__menning__5_trufelog__trufelog/MAN10001.px)
- **API**: {url} (POST query, json-stat2).
- **Selection**: year {year} (newest on the download date), every organisation, item "Total" (whole population).
- **Download date**: {today}
- **Reference date**: 1 January {year} (registration in religious and life stance organisations recorded in the
  National Registry); whole country only.
- **Licence**: CC BY 4.0 (Statistics Iceland, https://www.statice.is/about-statistics-iceland/terms-of-use/).
- **Files** (SHA-256):
{files}
"""


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = json.loads(requests.get(URL, timeout=120).content.decode("utf-8"))
    files = [write(OUT / "MAN10001.meta.json", meta)]
    year_var, org_var, item_var = meta["variables"]
    year = max(year_var["values"])
    query = [{"code": year_var["code"], "selection": {"filter": "item", "values": [year]}},
             {"code": org_var["code"], "selection": {"filter": "all", "values": ["*"]}},
             {"code": item_var["code"], "selection": {"filter": "item", "values": [TOTAL_POPULATION]}}]
    r = requests.post(URL, json={"query": query, "response": {"format": "json-stat2"}}, timeout=300)
    r.raise_for_status()
    data = json.loads(r.content.decode("utf-8"))
    files.append(write(OUT / "MAN10001.json", data))
    print(f"MAN10001: {year}, {len(data['value'])} cells")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(year=year, url=URL, today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
