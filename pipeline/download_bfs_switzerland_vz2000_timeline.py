r"""Download the Swiss Federal Population Census 2000 (FSO, Eidgenössische Volkszählung 2000) by commune, for the
timeline (QUESTIONS.md Q84).

  px-x-4003000000_122  resident population 2000 by type of residence, canton / district / commune and religion
  px-x-4003000000_123  ... by type of residence, canton / district / commune, citizenship (category) and main
                       language
  px-x-4003000000_181  ... by type of residence, canton / district / commune, citizenship (category), sex and place
                       of birth (QUESTIONS.md Q125; sex fixed to its total)
Both through the FSO PxWeb API (no key), JSON-stat 2.0, type of residence fixed to "Wirtschaftlicher Wohnsitz"
(economic residence, the residence concept of the census 2000 results), every region and category. The communes are
those of the census day (5 December 2000), so the official list of commune mutations from 6 December 2000 to
31 December 2023 (FSO historicised commune register; GISCO LAU 2024 = communes before the mutations of
1 January 2024, as in download_bfs_switzerland.py) is downloaded too.

Terms as the FSO STATPOP extracts (FSO terms of use, OPEN-BY on the FSO's published tables, none stated on the PxWeb
table): raw files not versioned (.gitignore), regenerate with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_bfs_switzerland_vz2000_timeline.py
Writes data/raw/switzerland/bfs_vz2000_timeline/{religion,language,birthplace}.partNN.json, mutations.csv + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_bfs_switzerland as base  # noqa: E402

RAW = schema.RAW_DIR / "switzerland" / "bfs_vz2000_timeline"
API = "https://www.pxweb.bfs.admin.ch/api/v1/de/{table}/{table}.px"
MUTATIONS = ("https://www.agvchapp.bfs.admin.ch/api/communes/mutations?startPeriod=06-12-2000"
             "&endPeriod=31-12-2023&includeTerritoryExchange=true")
RESIDENCE_DIM, ECONOMIC = "Wohnsitztyp", "1"
TABLES = {"religion": "px-x-4003000000_122", "language": "px-x-4003000000_123", "birthplace": "px-x-4003000000_181"}
# dimensions fixed to one value besides the type of residence: {table name: {dimension: value code}}
FIXED = {"birthplace": {"Geschlecht": "0"}}          # 0 = "Geschlecht - Total"

SOURCE_MD = """# FSO — Federal Population Census 2000 (Eidgenössische Volkszählung 2000) by commune (Federal Statistical Office, Switzerland)

- **API**: {api} (PxWeb, JSON-stat 2.0)
- **Tables**: `px-x-4003000000_122` (Wohnbevölkerung 2000 nach Wohnsitztyp, Kanton / Bezirk / Gemeinde und
  Religion) -> `religion.partNN.json`; `px-x-4003000000_123` (... Staatsangehörigkeit (Kategorie) und Hauptsprache) ->
  `language.partNN.json`; `px-x-4003000000_181` (... Staatsangehörigkeit (Kategorie), Geschlecht und Geburtsort; sex
  fixed to its total) -> `birthplace.partNN.json`. Type of residence fixed to "Wirtschaftlicher Wohnsitz" (economic residence); all regions
  (Switzerland, cantons, districts, communes of 5 December 2000) and all categories; split by region into parts of at most 80 000 cells.
- **Commune mutations**: {mutations} (FSO historicised commune register, CSV) -> `mutations.csv`.
- **Download date**: {date}
- **Licence / terms**: FSO terms of use; the FSO's published data tables carry the code OPEN-BY ("Open use. Must
  provide the source"), but the PxWeb tables themselves state no terms. Source to cite: Federal Statistical Office
  (FSO), Federal Population Census 2000. Raw files are not versioned (regenerate with
  `pipeline/download_bfs_switzerland_vz2000_timeline.py`).
- **Reference date**: census day 5 December 2000 (resident population at economic residence).
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
{files}
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    files = []

    def save(name: str, content: bytes) -> None:
        (RAW / name).write_bytes(content)
        files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        print(name, len(content), "bytes")

    for name, table in TABLES.items():
        url = API.format(table=table)
        meta = requests.get(url, headers=base.HEADERS, timeout=300).json()
        dims = {v["code"]: v["values"] for v in meta["variables"]}
        dims[RESIDENCE_DIM] = [ECONOMIC]
        for code, value in FIXED.get(name, {}).items():
            if value not in dims[code]:
                raise ValueError(f"{table}: no value {value} in {code}")
            dims[code] = [value]
        region = next(c for c in dims if c.startswith("Kanton"))
        per_region = 1
        for c, vals in dims.items():
            if c != region:
                per_region *= len(vals)
        step = max(1, base.MAX_CELLS // per_region)   # the API refuses (HTTP 403) extracts that are too large
        regions = dims[region]
        for part, start in enumerate(range(0, len(regions), step)):
            sel = dict(dims, **{region: regions[start:start + step]})
            query = [{"code": c, "selection": {"filter": "item", "values": v}} for c, v in sel.items()]
            body = json.dumps({"query": query, "response": {"format": "json-stat2"}}).encode("utf-8")
            content = base.post(url, body)
            if not content.lstrip().startswith(b"{"):
                raise ValueError(f"{table}: not JSON")
            save(f"{name}.part{part:02d}.json", content)
            time.sleep(base.PAUSE)
    r = requests.get(MUTATIONS, headers=base.HEADERS, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"MutationNumber,"):
        raise ValueError("mutations: unexpected content")
    save("mutations.csv", r.content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(api=API.format(table="<table>"), mutations=MUTATIONS,
                                                    date=dt.date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
