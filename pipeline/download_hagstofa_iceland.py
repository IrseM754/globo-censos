"""Download Iceland's population by citizenship and by country of birth per municipality at 1 January (Hagstofa).

Newest official figures for Iceland (QUESTIONS.md Q58): the National Registry as published by Statistics Iceland
(Hagstofa Íslands) in its PxWeb database, API v1 (no key), English edition, newest year:
  MAN04203  Population by sex, municipality and citizenship 1 January
  MAN12104  Population by sex, municipality and country of birth 1 January
Both sexes (total), every municipality and the total, every citizenship / country of birth.

Usage:  .venv\\Scripts\\python.exe pipeline/download_hagstofa_iceland.py
Writes data/raw/island/hagstofa/<table>.meta.json and <table>.json (json-stat2 answer) + SOURCE.md.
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

OUT = schema.RAW_DIR / "island" / "hagstofa"
API = "https://px.hagstofa.is/pxen/api/v1/en/Ibuar/mannfjoldi/3_bakgrunnur"
TABLES = {"MAN04203": "Rikisfang", "MAN12104": "Faedingarland"}

SOURCE_MD = """# Hagstofa Íslands (Statistics Iceland) — population by citizenship and by country of birth, 1 January {year}

- **Publisher**: Hagstofa Íslands (Statistics Iceland), PxWeb database.
- **API**: PxWeb v1, {api}/<folder>/<table>.px (POST query, json-stat2), English edition.
- **Tables**:
  - MAN04203 — Population by sex, municipality and citizenship 1 January
    (https://px.hagstofa.is/pxen/pxweb/en/Ibuar/Ibuar__mannfjoldi__3_bakgrunnur__Rikisfang/MAN04203.px)
  - MAN12104 — Population by sex, municipality and country of birth 1 January
    (https://px.hagstofa.is/pxen/pxweb/en/Ibuar/Ibuar__mannfjoldi__3_bakgrunnur__Faedingarland/MAN12104.px)
- **Selection**: sex = Total, every municipality and the total, every category, year {year} (newest year).
- **Download date**: {today}
- **Reference date**: 1 January {year} (population registered in Iceland).
- **Licence**: CC BY 4.0 (Statistics Iceland, https://www.statice.is/about-statistics-iceland/terms-of-use/).
- **Files** (SHA-256):
{files}
"""


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files, years = [], set()
    for table, folder in TABLES.items():
        url = f"{API}/{folder}/{table}.px"
        meta = json.loads(requests.get(url, timeout=120).content.decode("utf-8"))
        files.append(write(OUT / f"{table}.meta.json", meta))
        var = {v["text"].lower(): v for v in meta["variables"]}
        year_var = next(v for v in meta["variables"] if v.get("time"))
        sex_var = var["sex"]
        year = max(year_var["values"])
        years.add(year)
        query = [{"code": v["code"], "selection": {"filter": "all", "values": ["*"]}}
                 for v in meta["variables"] if v is not year_var and v is not sex_var]
        query += [{"code": sex_var["code"], "selection": {"filter": "item", "values": ["0"]}},
                  {"code": year_var["code"], "selection": {"filter": "item", "values": [year]}}]
        r = requests.post(url, json={"query": query, "response": {"format": "json-stat2"}}, timeout=300)
        r.raise_for_status()
        data = json.loads(r.content.decode("utf-8"))
        files.append(write(OUT / f"{table}.json", data))
        print(f"{table}: {year}, {len(data['value'])} cells")
    if len(years) != 1:
        raise RuntimeError(f"tables have different newest years: {sorted(years)}")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(year=years.pop(), api=API, today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
