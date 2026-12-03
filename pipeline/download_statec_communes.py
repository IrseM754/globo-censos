"""Download Luxembourg's 2021 census population by commune and citizenship / country of birth (STATEC, LUSTAT).

Newest official figures by commune for Luxembourg (QUESTIONS.md Q58). STATEC's annual register figures by commune
(LUSTAT DF_X021) give the total population only; nationality in detail (DF_B1113, 1 January) has no regional
dimension. The CTIE's RNPP extract on data.public.lu ("Number of citizens per nationality and municipality",
quarterly) counts every nationality a person holds (dual nationals once per nationality: the counts add up to far
more than the population), so it is not a partition of the population and is not used. The newest figures by
commune that partition the population are therefore the 2021 census (reference date 8 November 2021):

  DSD_CENSUS_GROUP7_10@DF_B1625  Population by canton and municipality, citizenship and sex
  DSD_CENSUS_GROUP7_10@DF_B1626  Population by canton and municipality, country of birth and sex

Files (data/raw/luxembourg/statec_communes/):
  DF_B1625.csv, DF_B1626.csv          SDMX-CSV (codes only), every cell of the dataflow
  CL_CANTON_MUNICIPALITY.xml          geography code list (cantons, communes, former communes; FR/EN/DE names)
  CL_CITIZEN.xml, CL_POB.xml          citizenship and country-of-birth code lists (names and hierarchy)
  SOURCE.md

Usage:  .venv\\Scripts\\python.exe pipeline/download_statec_communes.py
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "luxembourg" / "statec_communes"
API = "https://lustat.statec.lu/rest"
CSV_ACCEPT = "application/vnd.sdmx.data+csv;version=1.0.0"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
FLOWS = {"DF_B1625": "DSD_CENSUS_GROUP7_10@DF_B1625", "DF_B1626": "DSD_CENSUS_GROUP7_10@DF_B1626"}
CODELISTS = ["CL_CANTON_MUNICIPALITY", "CL_CITIZEN", "CL_POB"]

SOURCE_MD = """# STATEC Luxembourg — 2021 census: population by commune and citizenship / country of birth

- **Publisher**: STATEC (Institut national de la statistique et des études économiques du Grand-Duché de
  Luxembourg), LUSTAT database (.Stat Suite), census data ("Author: STATEC, Census data", published 18/12/2024).
- **Dataflows** (SDMX 2.1 REST, agency LU1, version 1.0):
  - `DSD_CENSUS_GROUP7_10@DF_B1625` — "Population by canton and municipality, citizenship and sex"
    ("Population par canton et commune selon la nationalité et le sexe"),
    https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]=DSD_CENSUS_GROUP7_10%40DF_B1625&df[ag]=LU1
  - `DSD_CENSUS_GROUP7_10@DF_B1626` — "Population by canton and municipality, country of birth and sex"
    ("Population par canton et commune selon le pays de naissance et le sexe"),
    https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]=DSD_CENSUS_GROUP7_10%40DF_B1626&df[ag]=LU1
- **API requests**:
{requests}
- **Selection**: everything (all sexes, the country, the 12 cantons and the 102 communes of the census date).
- **Reference date**: census of 8 November 2021 (population of usual residence; STATEC,
  https://statistiques.public.lu/en/recensement/histoire-et-apercu.html, and the grand-ducal regulation of
  30 July 2021 prescribing the census "au 8 novembre 2021").
- **Categories published by commune**: citizenship — Luxembourg, Foreign (EU-27), Foreign (non EU-27), Stateless,
  Not stated; country of birth — Luxembourg, Other EU-27 Member State, Foreign (non EU-27), Other, Not stated.
  STATEC publishes no finer breakdown by commune.
- **Download date**: {today}
- **Licence**: Creative Commons CC0 1.0 (STATEC portal legal notice, https://statistiques.public.lu/en/support/notice.html:
  published "without restriction, under the terms of the Universal Transfer in the Public Domain Creative Commons
  CC0 1.0"; STATEC asks reusers to cite it as the source). Raw files versioned.
- **Files** (SHA-256):
{files}
- **Transform**: `pipeline/transform_statec_communes.py`.
"""


def get(url: str, accept: str | None = None) -> bytes:
    headers = dict(HEADERS, **({"Accept": accept} if accept else {}))
    r = requests.get(url, headers=headers, timeout=180)
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(f"{name}.csv", f"{API}/data/LU1,{flow},1.0/all", CSV_ACCEPT) for name, flow in FLOWS.items()]
    jobs += [(f"{cl}.xml", f"{API}/codelist/LU1/{cl}/latest", None) for cl in CODELISTS]
    reqs, files = [], []
    for name, url, accept in jobs:
        body = get(url, accept)
        (OUT / name).write_bytes(body)
        reqs.append(f"  - `{name}`: {url}" + (f" (Accept: `{accept}`)" if accept else ""))
        files.append(f"  - `{name}` ({len(body)} bytes) `{hashlib.sha256(body).hexdigest()}`")
        print(OUT / name, len(body), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(requests="\n".join(reqs), today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
