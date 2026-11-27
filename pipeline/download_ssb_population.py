"""Download Norway's total population at 1 January (SSB, table 07459), newest year, for the F2 population field.

Phase 0c, F2 (QUESTIONS.md Q58.3): the total population of each region, from the most recent official population
statistic. Table 11366 (citizenship, used for the map mode) has no total and rounds counts of one and two persons,
so the total comes from StatBank table 07459 "Population, by sex and one-year age groups (M)": the population
register as published by Statistics Norway (SSB), PxWeb API v0 (no key), English edition. Sex and age are left out
of the query (both allow elimination, so SSB returns their totals); every region (whole country, counties,
municipalities, including historical codes), contents "Persons", newest year only.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ssb_population.py
Writes data/raw/norge/ssb_population/07459.meta.json and 07459.json (json-stat2 answer) + SOURCE.md.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import download_ssb_norway as ssb  # noqa: E402  (same API and file helper)
import schema  # noqa: E402

OUT = schema.RAW_DIR / "norge" / "ssb_population"
TABLE = "07459"
ELIMINATED = ("Kjonn", "Alder")   # sex and age: left out of the query -> totals

SOURCE_MD = """# SSB (Statistics Norway) — total population, 1 January {year}

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank.
- **Table**: 07459 — Population, by sex and one-year age groups (M) (https://www.ssb.no/en/statbank/table/07459/)
- **API**: PxWeb v0, {api}/{table} (POST query, json-stat2), English edition.
- **Selection**: every region (the whole country, counties, municipalities, including historical codes), sex and
  age eliminated (= totals, both variables allow elimination), contents "Persons", year {year} (newest year on the
  download date).
- **Download date**: {today}
- **Reference date**: 1 January {year} (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Files** (SHA-256, versioned; regenerate with `pipeline/download_ssb_population.py`):
{files}
- **Used for** (`pipeline/population_ssb_norway.py`): total population of Norway (NUTS 0), its counties (NUTS 3)
  and municipalities (LAU 2024), shown in the tooltip and panel (Phase 0c F2), never mixed with the map shares.
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = requests.get(f"{ssb.API}/{TABLE}", timeout=120).json()
    variables = {v["code"]: v for v in meta["variables"]}
    if any(not variables[c].get("elimination") for c in ELIMINATED):
        raise SystemExit(f"{TABLE}: sex or age can no longer be eliminated")
    files = [ssb.write(OUT / f"{TABLE}.meta.json", meta)]
    year = max(variables["Tid"]["values"])
    query = [{"code": "Region", "selection": {"filter": "all", "values": ["*"]}},
             {"code": "ContentsCode", "selection": {"filter": "item", "values": ["Personer1"]}},
             {"code": "Tid", "selection": {"filter": "item", "values": [year]}}]
    r = requests.post(f"{ssb.API}/{TABLE}", json={"query": query, "response": {"format": "json-stat2"}},
                      timeout=600)
    r.raise_for_status()
    files.append(ssb.write(OUT / f"{TABLE}.json", r.json()))
    print(f"{TABLE}: {year}, {len(r.json()['value'])} cells")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(year=year, api=ssb.API, table=TABLE,
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
