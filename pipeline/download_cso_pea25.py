"""Download Ireland's estimated population by citizenship from the CSO annual Population and Migration Estimates.

Newest official figures for Ireland's nationality (QUESTIONS.md Q58): CSO PxStat table
  PEA25  Estimated Population (thousands), by year, sex and citizenship group (persons in April)
published with the yearly Population and Migration Estimates (the April 2026 edition on 24 Aug 2026). Whole usually
resident population (Irish citizens included), the State only (the CSO publishes no regional breakdown by citizenship
in these estimates), citizenship in the CSO's five groups.

The PxStat REST API (no key) returns JSON-stat 2.0; the whole table (all years, both sexes / male / female) is
saved as-is.

Usage:  .venv\\Scripts\\python.exe pipeline/download_cso_pea25.py
Writes data/raw/eire/cso_pea25/PEA25.json + SOURCE.md.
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

OUT = schema.RAW_DIR / "eire" / "cso_pea25"
TABLE = "PEA25"
API = f"https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/{TABLE}/JSON-stat/2.0/en"
LICENCE = ("https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ (\"Statistical information on this website "
           "is accessible free of charge and licensed under Creative Commons Attribution (CC BY 4.0)\")")

SOURCE_MD = """# CSO — Population and Migration Estimates: estimated population by citizenship, April {year} (Central Statistics Office, Ireland)

- **Publisher**: Central Statistics Office (CSO), Ireland — annual Population and Migration Estimates (product PME).
- **Table**: {table} — {label} (https://data.cso.ie/table/{table}), last updated {updated}.
- **API**: {api} (PxStat REST API, JSON-stat 2.0, no key).
- **Selection**: the whole table as published (years {years}; both sexes, male, female; citizenship groups:
  {groups}). Unit: **thousand persons**, one decimal.
- **Download date**: {today}
- **Reference date**: April {year} (persons usually resident in the State in April; series from 2017 revised after
  Census 2022). The State only: no regional breakdown by citizenship in these estimates.
- **Licence**: {licence}. Source to cite: Central Statistics Office, Population and Migration Estimates. Raw file
  versioned (small).
- **Files** (SHA-256):
  - `{table}.json` — {sha}
- Transform: `pipeline/transform_cso_pea25.py`.
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(API, headers={"User-Agent": "census-globe-pipeline"}, timeout=180)
    r.raise_for_status()
    data = json.loads(r.content.decode("utf-8"))
    if data.get("extension", {}).get("matrix") != TABLE:
        raise RuntimeError(f"unexpected answer: {str(data)[:300]}")
    path = OUT / f"{TABLE}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    years = list(data["dimension"]["TLIST(A1)"]["category"]["label"].values())
    groups = list(data["dimension"]["C04004V04762"]["category"]["label"].values())
    (OUT / "SOURCE.md").write_text(
        SOURCE_MD.format(year=years[-1], table=TABLE, label=data["label"], updated=data["updated"][:10], api=API,
                         years=f"{years[0]}-{years[-1]}", groups="; ".join(f'"{g}"' for g in groups),
                         today=date.today().isoformat(), licence=LICENCE,
                         sha=hashlib.sha256(path.read_bytes()).hexdigest()),
        encoding="utf-8")
    print(f"{TABLE}: years {years[0]}-{years[-1]}, updated {data['updated']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
