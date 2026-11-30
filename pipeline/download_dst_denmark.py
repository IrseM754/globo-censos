"""Download Denmark's population by citizenship and country of origin (regions, newest quarter) and country of birth
(country) from DST.

Newest official figures for Denmark (QUESTIONS.md Q58), from the Central Person Register as published by
Statistics Denmark (DST) in StatBank, API https://api.statbank.dk/v1 (no key), English edition. Two sources, each
with its own reference date and SOURCE.md:
  danmark/dst_folk1b  FOLK1B  Population at the first day of the quarter by region, sex, age and citizenship -
                              newest quarter, both sexes, all ages, every region (Denmark, the 5 regions, the
                              municipalities) and every citizenship
  danmark/dst_folk1c  FOLK1C  Population at the first day of the quarter by region, sex, age, ancestry and country
                              of origin - newest quarter, both sexes, all ages, all ancestries, every region and
                              every country of origin (persons of Danish origin = "Denmark")
  danmark/dst_bef5    BEF5    Population 1 January by sex, age and country of birth - newest year, whole country
                              (sex and age eliminated = totals)

Usage:  .venv\\Scripts\\python.exe pipeline/download_dst_denmark.py
Writes data/raw/danmark/dst_<table>/<TABLE>.meta.json (tableinfo) and <TABLE>.csv (StatBank CSV with codes and
labels, as served) + SOURCE.md.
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

API = "https://api.statbank.dk/v1"
HEADERS = {"User-Agent": "globo-censos-pipeline/1.0"}
# table -> (variable selection, description); the time variable is added with the newest period. Variables left
# out are eliminated by StatBank (totals).
TABLES = {
    "FOLK1B": ({"OMRÅDE": ["*"], "KØN": ["TOT"], "ALDER": ["IALT"], "STATSB": ["*"]},
               "Population at the first day of the quarter by region, sex, age and citizenship",
               "both sexes, all ages, every region (Denmark, regions, municipalities) and every citizenship",
               "first day of quarter {period}"),
    "FOLK1C": ({"OMRÅDE": ["*"], "KØN": ["TOT"], "ALDER": ["IALT"], "HERKOMST": ["TOT"], "IELAND": ["*"]},
               "Population at the first day of the quarter by region, sex, age (5 years age groups), ancestry and "
               "country of origin",
               "both sexes, all ages, all ancestries, every region (Denmark, regions, municipalities) and every "
               "country of origin",
               "first day of quarter {period}"),
    "BEF5": ({"FODLAND": ["*"]},
             "Population 1 January by sex, age and country of birth",
             "whole country, sex and age eliminated (totals), every country of birth",
             "1 January {period}"),
}

SOURCE_MD = """# DST (Statistics Denmark) — {table}: {title}, {period}

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: {table} — {title} (https://www.statbank.dk/{table})
- **API**: {api}/data (POST, CSV with codes and labels, lang=en); table metadata from {api}/tableinfo/{table}.
- **Selection**: period {period} (newest on the download date), {selection}.
- **Download date**: {today}
- **Reference date**: {reference} (persons in the Central Person Register).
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
    for table, (sel, title, selection, reference) in TABLES.items():
        out = schema.RAW_DIR / "danmark" / f"dst_{table.lower()}"
        out.mkdir(parents=True, exist_ok=True)
        info = json.loads(fetch(f"{API}/tableinfo/{table}?lang=en&format=JSON").decode("utf-8"))
        meta = out / f"{table}.meta.json"
        meta.write_text(json.dumps(info, ensure_ascii=False, indent=0), encoding="utf-8")
        time_var = next(v for v in info["variables"] if v["time"])
        period = time_var["values"][-1]["id"]
        body = {"table": table, "format": "CSV", "lang": "en", "delimiter": "Semicolon",
                "valuePresentation": "CodeAndValue",
                "variables": [{"code": c, "values": v} for c, v in sel.items()]
                + [{"code": time_var["id"], "values": [period]}]}
        content = fetch(f"{API}/data", body)
        csv = out / f"{table}.csv"
        csv.write_bytes(content)
        print(f"{table}: {period}, {len(content.splitlines()) - 1} rows")
        (out / "SOURCE.md").write_text(SOURCE_MD.format(
            table=table, title=title, period=period, api=API, selection=selection, today=date.today().isoformat(),
            reference=reference.format(period=period), files="\n".join([digest(meta), digest(csv)])),
            encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
