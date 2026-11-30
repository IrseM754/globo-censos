r"""Download older years of Sweden's population by country of birth and by foreign/Swedish background (SCB), for the
timeline (QUESTIONS.md Q84).

The newest year comes from download_scb_sweden.py (the "CKM" tables, 2025 on). The same variables before 2025 are
published in SCB's earlier tables, PxWeb API v1 (no key), English edition:
  BE0101E/FolkmRegFlandK  Population by region, country of birth and sex. Year 2000 - 2024 (counties, municipalities)
  BE0101Q/UtlSvBakgFin    Number of persons with foreign or Swedish background (detailed division) by region, age and
                          sex. Year 2002 - 2024 (country, counties, municipalities; one cell per age and sex)
Years: those of config/timeline.yaml from 2006 on (Knivsta was split from Uppsala municipality on 1 January 2003, so
the earlier figures of Uppsala cover another territory and are left out).

Usage:  .venv\Scripts\python.exe pipeline/download_scb_sweden_timeline.py
Writes data/raw/sverige/scb_timeline/<table>_<year>[_<sex>].json (json-stat2) + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "sverige" / "scb_timeline"
API = "https://api.scb.se/OV0104/v1/doris/en/ssd/BE/BE0101"
FIRST_YEAR = 2006
# table -> (selection, split): None = every value; `split` = a variable queried one value at a time (SCB answers at
# most 150 000 cells per query).
TABLES = {
    "BE0101E/FolkmRegFlandK": ({"Region": None, "Fodelseregion": None, "Kon": ["1+2"]}, None),
    "BE0101Q/UtlSvBakgFin": ({"Region": None, "UtlBakgrund": None, "Alder": None, "Kon": None}, "Kon"),
}

SOURCE_MD = """# SCB (Statistics Sweden) — population by country of birth and by foreign/Swedish background, 31 December, older years

- **API**: PxWeb v1, {api}/<table> (POST query, json-stat2), English edition.
- **Tables**: `BE0101E/FolkmRegFlandK` (population by region, country of birth and sex, 2000-2024) and
  `BE0101Q/UtlSvBakgFin` (foreign/Swedish background, detailed division, by region, age and sex, 2002-2024).
- **Selection**: both sexes, every age (summed in the transform), every region; years {years}.
- **Download date**: {today}
- **Licence**: CC0 (SCB open data).
- **Reference dates**: 31 December of each year (population register).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest year comes from `../scb/`.
- **Files** (sha256):
{files}
"""


def years() -> list[int]:
    cfg = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))
    return [y for y in cfg["years"] if y >= FIRST_YEAR]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files, wanted = [], years()
    for table, (sel, split) in TABLES.items():
        name = table.split("/")[1]
        meta = requests.get(f"{API}/{table}", timeout=120).json()
        var = {v["code"]: v["values"] for v in meta["variables"]}
        for year in [y for y in wanted if str(y) in var["Tid"]]:
            for part in (var[split] if split else [None]):
                query = [{"code": c, "selection": {"filter": "all", "values": ["*"]} if v is None
                          else {"filter": "item", "values": v}} for c, v in sel.items() if c != split]
                if split:
                    query.append({"code": split, "selection": {"filter": "item", "values": [part]}})
                query.append({"code": "Tid", "selection": {"filter": "item", "values": [str(year)]}})
                r = requests.post(f"{API}/{table}", json={"query": query, "response": {"format": "json-stat2"}},
                                  timeout=300)
                r.raise_for_status()
                path = OUT / (f"{name}_{year}" + (f"_{part}" if split else "") + ".json")
                path.write_text(json.dumps(r.json(), ensure_ascii=False), encoding="utf-8")
                files.append(f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}")
                print(path.name, len(r.json()["value"]), "cells")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(api=API, years=", ".join(map(str, wanted)),
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
