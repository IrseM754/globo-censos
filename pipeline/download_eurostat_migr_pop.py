"""Download Eurostat's annual population by citizenship / country of birth (migr_pop1ctz, migr_pop3ctb) for the
countries where it is the newest official national breakdown (QUESTIONS.md Q58).

Eurostat collects these figures every year from the national statistical institutes (population on 1 January,
Regulation (EU) 1260/2013 and 862/2007), whole population (nationals included), by every country of citizenship /
birth, at national level only. Only the countries in COUNTRIES are requested: each one is added after checking that
nothing newer with a full breakdown exists at its national statistical office (PROGRESS.md, Phase 0c).

Usage:  .venv\\Scripts\\python.exe pipeline/download_eurostat_migr_pop.py
Writes data/raw/europa/eurostat_<dataset>/<dataset>.json + SOURCE.md for both datasets (newest year only).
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

URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
# Each country is added after checking its national statistical office (PROGRESS.md, Phase 0c):
#   HU: KSH publishes only 11 citizenships and no countries of birth for 1 Jan 2026.
#   RO: INS TEMPO has no population by citizenship or country of birth by country (POP105B groups citizenships
#       by human development index only).
#   BG: NSI publishes the population on 31 Dec 2025 by district, sex and age only (no citizenship or country of
#       birth); its residence-permit statistics are permits granted in the year (a flow, foreigners only).
#   SI: SURS publishes the population by country of citizenship (05E1008S, 1 Jan 2025, already used: the transform
#       skips SI in migr_pop1ctz) but country of birth only up to 2021 (05E4003S/05E4021S); by statistical region
#       only foreigners by 3 groups of citizenship (05E1018S, used by transform_surs_slovenia_foreigners.py).
#   LU: STATEC publishes the population by every nationality on 1 Jan 2026 for Luxembourg as a whole (LUSTAT
#       DF_B1113, used by transform_statec_luxembourg.py: the transform skips LU in migr_pop1ctz) but no annual
#       population by country of birth (only the 2021 census tables).
#   BE: Statbel publishes the population by nationality and country of birth by municipality, but its download
#       portal (be.STAT) sits behind an anti-bot page (QUESTIONS.md Q63): Eurostat 1 Jan 2025 for Belgium as a whole.
#   IT: ISTAT (demo.istat.it) publishes foreign residents by citizenship by municipality (1 Jan 2025; transform
#       stuck on the official English country names, PROGRESS.md) and no annual country of birth for everybody:
#       Eurostat 1 Jan 2025 for Italy as a whole, nationals included.
#   NO: SSB has no table with every country of birth and the Norwegian-born (05185 covers immigrants only):
#       country of birth from Eurostat; citizenship comes from SSB 11366 at 1 Jan 2026 (skipped below).
#   CZ: CZSO publishes foreigners only by citizenship (290038, used by transform_czso_cizinci.py) and no annual
#       country of birth: Eurostat 1 Jan 2025 for Czechia as a whole, whole population.
#   LV: CSP register tables (1 Jan 2026) give citizenship status and 5 groups of country of birth, no countries of
#       citizenship: citizenship by country from Eurostat; country of birth stays the register (skipped below).
#   Checked 2026-11-26 with a probe of both datasets for 25 countries: no country-level breakdown at all for CY,
#   MT, LI, PL, MK, CH, IE (birth), DK, DE (birth); FR and ES only 26/52 broad items (not added).
COUNTRIES = ["HU", "RO", "BG", "SI", "LU", "BE", "IT", "NO", "CZ", "LV"]
DATASETS = {
    "migr_pop1ctz": ("citizen", "Population on 1 January by age group, sex and citizenship", "citizenship_country"),
    "migr_pop3ctb": ("c_birth", "Population on 1 January by age group, sex and country of birth", "country_of_birth"),
}

SOURCE_MD = """# Eurostat — {dataset}: {title}

- **URL**: {url}
- **Query**: {params}
- **Download date**: {today} (dataset last updated by Eurostat {updated})
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: 1 January {year} (newest year published for the requested countries).
- **Countries**: {countries} — national level only (Eurostat publishes these tables by country, not by region).
- **Variable**: `{variable}` (dimension `{dim}`), whole population, every country as published, nationals as
  `NAT` («Reporting country»). Filters: age = total, sex = total, unit = number.
- **Files** (SHA-256):
  - `{dataset}.json` — {sha}
- **Reproduce**: `pipeline/download_eurostat_migr_pop.py` + `pipeline/transform_eurostat_migr_pop.py {dataset}`.
"""


def download(dataset: str) -> None:
    dim, title, variable = DATASETS[dataset]
    out = schema.RAW_DIR / "europa" / ("eurostat_" + dataset) / (dataset + ".json")
    out.parent.mkdir(parents=True, exist_ok=True)
    params = {"format": "JSON", "lang": "EN", "age": "TOTAL", "sex": "T", "unit": "NR", "geo": COUNTRIES,
              "lastTimePeriod": 1}
    r = requests.get(URL + dataset, params=params, timeout=300, headers={"User-Agent": "census-globe-pipeline"})
    r.raise_for_status()
    d = json.loads(r.content.decode("utf-8"))
    (year,) = d["dimension"]["time"]["category"]["index"]
    out.write_bytes(r.content)
    (out.parent / "SOURCE.md").write_text(SOURCE_MD.format(
        dataset=dataset, title=title, url=URL + dataset, params=params, today=date.today().isoformat(),
        updated=d.get("updated", "?"), year=year, countries=", ".join(COUNTRIES), variable=variable, dim=dim,
        sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    print(out, len(r.content), "bytes; year", year)


if __name__ == "__main__":
    for ds in sys.argv[1:] or list(DATASETS):
        download(ds)
