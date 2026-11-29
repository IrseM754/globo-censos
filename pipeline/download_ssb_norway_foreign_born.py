"""Download Norway's foreign-born population by country of birth at 1 January (SSB, table 05185), newest year
(QUESTIONS.md Q71 = 1: a national "foreign-born only" variant; the 2021 census stays the main country of birth).

StatBank table 05185 "Foreign-born, by sex, country background": persons registered as residents in Norway who were
born abroad, by their country of birth ("country background" of the foreign-born = own country of birth), for the
whole country only. PxWeb API v0 (no key), English edition. Two answers: every country with sex eliminated (the
total of both sexes, as PxWeb publishes it), and the published total of all countries (country also eliminated), so
the transform can check that the countries add up to it.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ssb_norway_foreign_born.py
Writes data/raw/norge/ssb_05185/05185.meta.json, 05185.json, 05185_total.json + SOURCE.md.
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

OUT = schema.RAW_DIR / "norge" / "ssb_05185"
API = "https://data.ssb.no/api/v0/en/table"
TABLE = "05185"

SOURCE_MD = """# SSB (Statistics Norway) — foreign-born population by country of birth, 1 January {year}

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank.
- **Table**: 05185 — Foreign-born, by sex, country background (https://www.ssb.no/en/statbank/table/05185/)
- **API**: PxWeb v0, {api}/{table} (POST query, json-stat2), English edition.
- **Selection**: `05185.json` every country background, sex eliminated (both sexes), contents "Foreign-born", year
  {year}; `05185_total.json` the same with the country eliminated (published total of the foreign-born).
- **Coverage**: Norway as a whole only; foreign-born residents only (persons born in Norway are not in the table).
- **Download date**: {today}
- **Reference date**: 1 January {year} (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Files** (SHA-256):
{files}
- **Reproduce**: `pipeline/download_ssb_norway_foreign_born.py` + `pipeline/transform_ssb_norway_foreign_born.py`.
"""


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def post(query: list) -> dict:
    r = requests.post(f"{API}/{TABLE}", json={"query": query, "response": {"format": "json-stat2"}}, timeout=300)
    r.raise_for_status()
    return r.json()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = requests.get(f"{API}/{TABLE}", timeout=120).json()
    files = [write(OUT / f"{TABLE}.meta.json", meta)]
    year = max(next(v for v in meta["variables"] if v["code"] == "Tid")["values"])
    base = [{"code": "ContentsCode", "selection": {"filter": "item", "values": ["Personer"]}},
            {"code": "Tid", "selection": {"filter": "item", "values": [year]}}]
    countries = post([{"code": "Landbakgrunn", "selection": {"filter": "all", "values": ["*"]}}, *base])
    files.append(write(OUT / f"{TABLE}.json", countries))
    files.append(write(OUT / f"{TABLE}_total.json", post(base)))
    print(f"{TABLE}: {year}, {len(countries['value'])} cells")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(year=year, api=API, table=TABLE, today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
