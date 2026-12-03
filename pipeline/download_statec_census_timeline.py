r"""Download Luxembourg's population by citizenship and by country of birth at the censuses (STATEC, LUSTAT
dataflows DF_B1753 and DF_B1754), for the timeline (QUESTIONS.md Q84).

STATEC's historical census tables ("Population change by citizenship 1875 - 2021", "Population change by country of
birth 1880 - 2021") give Luxembourg as a whole at every census; transform_statec_census_timeline.py uses the censuses
of 2001 (15 February 2001) and 2011 (1 February 2011). Neither STATEC's LUSTAT database nor the 2011 census
publications give citizenship, country of birth or language per commune for 2001 or 2011 in a table (the 2011 census
notes are PDF analyses; LUSTAT's census tables by commune, DF_B1625/DF_B1626, hold the 2021 census only).

Same SDMX 2.1 REST API as download_statec_luxembourg.py (no key). Files (data/raw/luxembourg/statec_census_timeline/):
  DF_B1753.csv / DF_B1754.csv   SDMX-CSV (codes only), every code and census year
  DSD_CENSUS_HIST.structure.xml the dataflows, data structure and code lists (French, English, German names)
  SOURCE.md

Licence CC0 1.0 (STATEC portal legal notice): raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_statec_census_timeline.py
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "luxembourg" / "statec_census_timeline"
API = "https://lustat.statec.lu/rest"
FLOWS = ("DF_B1753", "DF_B1754")
DSD = "DSD_CENSUS_HIST"
CSV_ACCEPT = "application/vnd.sdmx.data+csv;version=1.0.0"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# STATEC Luxembourg — population by citizenship and by country of birth at the censuses 2001 and 2011

- **Publisher**: STATEC (Institut national de la statistique et des études économiques du Grand-Duché de
  Luxembourg), LUSTAT database (.Stat Suite), census data ("Author: STATEC, Census data").
- **Dataflows** (SDMX 2.1 REST, agency LU1):
  - `{dsd}@DF_B1753` — "Population change by citizenship 1875 - 2021" ("Evolution de la population par
    nationalité"), https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]={dsd}%40DF_B1753&df[ag]=LU1
  - `{dsd}@DF_B1754` — "Population change by country of birth 1880 - 2021" ("Evolution de la population par pays
    de naissance"), https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]={dsd}%40DF_B1754&df[ag]=LU1
- **API requests**:
{requests}
- **Selection**: everything (all codes, all census years); the transform uses the censuses of 1991, 2001 and 2011 only
  (the 2021 census and the newer register figures are other sources).
- **Reference dates**: census of 1 March 1991 (first step of the timeline, QUESTIONS.md Q125); census of
  15 February 2001; census of 1 February 2011 (population of usual residence).
- **Geography**: Luxembourg as a whole (the dataflows have no regional dimension).
- **Download date**: {today}
- **Licence**: Creative Commons CC0 1.0 (STATEC portal legal notice, https://statistiques.public.lu/en/support/notice.html:
  published "without restriction, under the terms of the Universal Transfer in the Public Domain Creative Commons
  CC0 1.0"; STATEC asks reusers to cite it as the source). Raw files versioned.
- **Files** (SHA-256):
{files}
- **Use**: older census figures for the timeline (QUESTIONS.md Q84); transform:
  `pipeline/transform_statec_census_timeline.py`.
"""


def get(url: str, accept: str | None = None) -> bytes:
    headers = dict(HEADERS, **({"Accept": accept} if accept else {}))
    r = requests.get(url, headers=headers, timeout=180)
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(f"{flow}.csv", f"{API}/data/LU1,{DSD}@{flow},/all", CSV_ACCEPT) for flow in FLOWS]
    jobs.append((f"{DSD}.structure.xml", f"{API}/dataflow/LU1/{DSD}@{FLOWS[0]}/latest?references=all", None))
    reqs, files = [], []
    for name, url, accept in jobs:
        content = get(url, accept)
        (OUT / name).write_bytes(content)
        reqs.append(f"  - `{name}`: {url}" + (f" (Accept: `{accept}`)" if accept else ""))
        files.append(f"  - `{name}` ({len(content)} bytes) `{hashlib.sha256(content).hexdigest()}`")
        print(name, len(content), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(dsd=DSD, requests="\n".join(reqs), today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
