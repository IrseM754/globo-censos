"""Download Luxembourg's population by nationality in detail on 1 January (STATEC, LUSTAT dataflow DF_B1113).

Newest official figures for Luxembourg (QUESTIONS.md Q58): STATEC's annual population statistics (population register
RNPP, STATEC and CTIE), "Population by nationalities in detail on 1st January", every nationality including
Luxembourgish, for Luxembourg as a whole (STATEC does not publish nationality by country per canton or commune).
LUSTAT is a .Stat Suite portal with an SDMX 2.1 REST API (no key).

Files (data/raw/luxembourg/statec_lustat/):
  DF_B1113.csv            SDMX-CSV (codes only), every population code, newest 1 January only
  CL_B1113_POPULATION.xml the code list of the dataflow: French, English and German names and the hierarchy
                          (parent codes), needed to tell the leaves from the aggregates
  SOURCE.md

Usage:  .venv\\Scripts\\python.exe pipeline/download_statec_luxembourg.py
"""
from __future__ import annotations

import csv
import hashlib
import io
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "luxembourg" / "statec_lustat"
API = "https://lustat.statec.lu/rest"
FLOW = "LU1,DF_B1113,1.2"
CODELIST = "CL_B1113_POPULATION"
CSV_ACCEPT = "application/vnd.sdmx.data+csv;version=1.0.0"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# STATEC Luxembourg — population by nationalities in detail on 1 January {year}

- **Publisher**: STATEC (Institut national de la statistique et des études économiques du Grand-Duché de
  Luxembourg), LUSTAT database (.Stat Suite). Figures from the national register of natural persons (RNPP),
  "Source: STATEC, as from 2017 Source: STATEC and CTIE" (series note of the dataflow).
- **Dataflow**: LU1 / DF_B1113 version 1.2 — "Population by nationalities in detail on 1st January"
  ("Population par nationalités détaillées au 1er janvier"),
  https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]=DF_B1113&df[ag]=LU1
- **API requests** (SDMX 2.1 REST):
  - data: {data_url} (Accept: `{accept}`)
  - code list: {cl_url}
- **Selection**: every population code (total, Luxembourgers, foreigners, continents, groups and countries),
  newest reference date only ({year}-01-01). Luxembourg as a whole: the dataflow has no regional dimension.
- **Download date**: {today}
- **Reference date**: 1 January {year} (population of usual residence in Luxembourg).
- **Licence**: Creative Commons CC0 1.0 (STATEC portal legal notice, https://statistiques.public.lu/en/support/notice.html:
  published "without restriction, under the terms of the Universal Transfer in the Public Domain Creative Commons
  CC0 1.0"; STATEC asks reusers to cite it as the source).
- **Files** (SHA-256):
{files}
"""


def get(url: str, accept: str | None = None) -> bytes:
    headers = dict(HEADERS, **({"Accept": accept} if accept else {}))
    r = requests.get(url, headers=headers, timeout=180)
    r.raise_for_status()
    return r.content


def newest_year() -> int:
    """Newest reference year of the total population series (L01)."""
    body = get(f"{API}/data/{FLOW}/L01.A?lastNObservations=1", CSV_ACCEPT).decode("utf-8-sig")
    (row,) = list(csv.DictReader(io.StringIO(body)))
    return int(row["TIME_PERIOD"][:4])


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    year = newest_year()
    data_url = f"{API}/data/{FLOW}/all?startPeriod={year}&endPeriod={year}"
    cl_url = f"{API}/codelist/LU1/{CODELIST}/latest"
    files = []
    for name, url, accept in [("DF_B1113.csv", data_url, CSV_ACCEPT), (f"{CODELIST}.xml", cl_url, None)]:
        body = get(url, accept)
        (OUT / name).write_bytes(body)
        files.append(f"  - `{name}` — {hashlib.sha256(body).hexdigest()}")
        print(OUT / name, len(body), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(year=year, data_url=data_url, accept=CSV_ACCEPT, cl_url=cl_url,
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    print("reference year", year)
    return 0


if __name__ == "__main__":
    sys.exit(main())
