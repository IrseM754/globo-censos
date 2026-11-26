"""Download Denmark's population by citizenship (regions, newest quarter) and country of birth (country) from DST.

Newest official figures for Denmark (QUESTIONS.md Q58), from the Central Person Register as published by
Statistics Denmark (DST) in StatBank, API https://api.statbank.dk/v1 (no key), English edition:
  FOLK1B  Population at the first day of the quarter by region, sex, age and citizenship - newest quarter, both
          sexes, all ages, every region (Denmark, the 5 regions, the 98 municipalities) and every citizenship
  BEF5    Population 1 January by sex, age and country of birth - newest year, whole country (sex and age
          eliminated = totals)

Usage:  .venv\\Scripts\\python.exe pipeline/download_dst_denmark.py
Writes data/raw/danmark/dst/<table>.meta.json (tableinfo) and <table>.csv (StatBank CSV, as served) + SOURCE.md.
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

OUT = schema.RAW_DIR / "danmark" / "dst"
API = "https://api.statbank.dk/v1"
HEADERS = {"User-Agent": "globo-censos-pipeline/1.0"}
# table -> {variable: values}; the time variable is added with the newest period. Variables left out are
# eliminated by StatBank (totals).
TABLES = {
    "FOLK1B": {"OMRÅDE": ["*"], "KØN": ["TOT"], "ALDER": ["IALT"], "STATSB": ["*"]},
    "BEF5": {"FODLAND": ["*"]},
}

SOURCE_MD = """# DST (Statistics Denmark) — population by citizenship ({folk1b}) and by country of birth ({bef5})

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **API**: {api}/data (POST, CSV, lang=en); table metadata from {api}/tableinfo/<table>.
- **Tables**:
  - FOLK1B — Population at the first day of the quarter by region, sex, age and citizenship
    (https://www.statbank.dk/FOLK1B): period {folk1b}, both sexes, all ages, every region and citizenship.
  - BEF5 — Population 1 January by sex, age and country of birth (https://www.statbank.dk/BEF5): year {bef5},
    whole country, sex and age eliminated (totals).
- **Download date**: {today}
- **Reference dates**: first day of quarter {folk1b} (FOLK1B); 1 January {bef5} (BEF5).
- **Licence**: DST open data, free reuse with source attribution
  (https://www.dst.dk/en/OmDS/omdatabanken/licens - Creative Commons Attribution 4.0).
- **Files** (SHA-256):
{files}
"""


def fetch(url: str, body: dict | None = None) -> bytes:
    r = (requests.post(url, json=body, headers=HEADERS, timeout=300) if body is not None
         else requests.get(url, headers=HEADERS, timeout=120))
    r.raise_for_status()
    return r.content


def digest(path: Path) -> str:
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files, periods = [], {}
    for table, sel in TABLES.items():
        info = json.loads(fetch(f"{API}/tableinfo/{table}?lang=en&format=JSON").decode("utf-8"))
        path = OUT / f"{table}.meta.json"
        path.write_text(json.dumps(info, ensure_ascii=False, indent=0), encoding="utf-8")
        files.append(digest(path))
        time_var = next(v for v in info["variables"] if v["time"])
        period = time_var["values"][-1]["id"]
        periods[table] = period
        body = {"table": table, "format": "CSV", "lang": "en", "delimiter": "Semicolon",
                "variables": [{"code": c, "values": v} for c, v in sel.items()]
                + [{"code": time_var["id"], "values": [period]}]}
        content = fetch(f"{API}/data", body)
        path = OUT / f"{table}.csv"
        path.write_bytes(content)
        files.append(digest(path))
        print(f"{table}: {period}, {len(content.splitlines()) - 1} rows")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(api=API, today=date.today().isoformat(), folk1b=periods["FOLK1B"],
                                                    bef5=periods["BEF5"], files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
