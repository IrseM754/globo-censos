"""Download Sweden's population by country of birth and by citizenship at 31 December (SCB), newest year.

Newest official figures for Sweden (QUESTIONS.md Q58): the population register as published by Statistics Sweden
(SCB) in the Statistical Database, PxWeb API v1 (no key), English edition:
  BE0101E/FolkmRegFlandKCKM  Population by region, country of birth and sex (country, counties, municipalities)
  BE0101F/UtlmedbRCKM        Foreign citizens by country of citizenship, age and sex (Sweden)
  BE0101F/FolkmMedblandHVD   Population by group of citizenship (Swedish citizens / other EU / non-EU / stateless /
                             unknown) and Human Development Index (Sweden)
  BE0101Q/UtlSvBakgFinCKM    Number of persons by region, foreign/Swedish background (detailed division), age and
                             sex (country, counties, municipalities)
Both sexes, all ages, newest year of each table (they must agree).

Usage:  .venv\\Scripts\\python.exe pipeline/download_scb_sweden.py
Writes data/raw/sverige/scb/<table>.meta.json (variable lists) and <table>.json (json-stat2 answer) + SOURCE.md.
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

OUT = schema.RAW_DIR / "sverige" / "scb"
API = "https://api.scb.se/OV0104/v1/doris/en/ssd/BE/BE0101"
# table -> {variable code: selection}; None = every value, a list = those values; "Tid" is set to the newest year.
TABLES = {
    "BE0101E/FolkmRegFlandKCKM": {"Region": None, "Fodelseregion": None, "Kon": ["TotSa"]},
    "BE0101F/UtlmedbRCKM": {"Medbland": None, "Alder": ["TotSA"], "Kon": ["TotSa"]},
    "BE0101F/FolkmMedblandHVD": {"Medborgarskap": None, "HDI": ["TOT"], "Kon": ["1+2"], "Alder": ["TOT1"]},
    "BE0101Q/UtlSvBakgFinCKM": {"Region": None, "UtlBakgrund": None, "Alder": ["TOT1"], "Kon": ["TotSa"]},
}

SOURCE_MD = """# SCB (Statistics Sweden) — population by country of birth and by citizenship, 31 December {year}

- **Publisher**: Statistiska centralbyrån (SCB), Statistical Database (Statistikdatabasen).
- **API**: PxWeb v1, {api}/<table> (POST query, json-stat2), English edition.
- **Tables**:
  - BE0101E/FolkmRegFlandKCKM — Population by region, country of birth and sex (Sweden, 21 counties, 290 municipalities)
  - BE0101F/UtlmedbRCKM — Foreign citizens by country of citizenship, age and sex (Sweden)
  - BE0101F/FolkmMedblandHVD — Population by group of citizenship and Human Development Index (Sweden)
  Table pages: https://www.statistikdatabasen.scb.se/pxweb/en/ssd/START__BE__BE0101__BE0101E/FolkmRegFlandKCKM/
  and https://www.statistikdatabasen.scb.se/pxweb/en/ssd/START__BE__BE0101__BE0101F/
- **Selection**: both sexes, all ages, year {year} (newest year of every table on the download date).
- **Download date**: {today}
- **Reference date**: 31 December {year} (population registered in Sweden).
- **Licence**: CC BY 4.0 (SCB open data, https://www.scb.se/en/services/open-data-api/).
- **Files** (SHA-256):
{files}
"""


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files, years = [], set()
    for table, sel in TABLES.items():
        name = table.split("/")[1]
        meta = requests.get(f"{API}/{table}", timeout=120).json()
        files.append(write(OUT / f"{name}.meta.json", meta))
        tid = next(v for v in meta["variables"] if v["code"] == "Tid")["values"]
        year = max(tid)
        years.add(year)
        query = [{"code": c, "selection": {"filter": "all", "values": ["*"]} if v is None
                  else {"filter": "item", "values": v}} for c, v in sel.items()]
        query.append({"code": "Tid", "selection": {"filter": "item", "values": [year]}})
        r = requests.post(f"{API}/{table}", json={"query": query, "response": {"format": "json-stat2"}}, timeout=300)
        r.raise_for_status()
        files.append(write(OUT / f"{name}.json", r.json()))
        print(f"{table}: {year}, {len(r.json()['value'])} cells")
    if len(years) != 1:
        raise RuntimeError(f"tables have different newest years: {sorted(years)}")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(year=years.pop(), api=API, today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
