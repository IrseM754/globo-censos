"""Download the Irish Census 2022 Small Area Population Statistics (SAPS) of the CSO for local electoral
areas (LEA), NUTS3 regions and the State, plus the SAPS glossary (variable labels).

Saves, as-is, to data/raw/eire/cso_saps2022/ with a SOURCE.md. CC BY 4.0, ~0.7 MB → versioned.

Usage: python download_cso_ireland.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.cso.ie/en/census/census2022/census2022smallareapopulationstatistics/"
BASE = "https://www.cso.ie/en/media/csoie/census/census2022/"
FILES = {"SAPS_2022_CSOLEA270923.csv": "SAPS by CSO local electoral area (LEA), incl. a row for the State",
         "SAPS_2022_nuts3270923.csv": "SAPS by NUTS3 region, incl. a row for the State",
         "Glossary_Saps_2022_REVISED_21102024.xlsx": "SAPS glossary: column code -> theme, table, description"}
LICENCE = ("https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ (\"Statistical information on this website "
           "is accessible free of charge and licensed under Creative Commons Attribution (CC BY 4.0)\")")
OUT_DIR = schema.RAW_DIR / "eire" / "cso_saps2022"

SOURCE_MD = """# CSO — Census 2022 Small Area Population Statistics (SAPS): place of birth, citizenship, ethnic or cultural background, religion (Central Statistics Office, Ireland)

- **Page**: {page}
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: {licence}. Source to cite: Central Statistics Office, Census of Population 2022, Small Area
  Population Statistics. Raw files versioned.
- **Reference year**: 2022 (census night 3 April 2022; usually resident population).
- **Layout**: CSV in Windows-1252, one row per area: `GUID`, `GEOGID` (LEA: 7-8 digit code = GISCO LAU 2024
  `IE_<code zero-padded to 8>`; NUTS3: NUTS code; the State: "Ireland"/"IE0"), `GEOGDESC`, then one column per SAPS
  cell. Columns used (labels from the glossary):
  - Theme 2 Table 1 "Usually resident population by place of birth and citizenship": `T2_1*BP` birthplace
    (Ireland, UK, Poland, India, Other EU27 (2020), Rest of world; total `T2_1TBP`) and `T2_1*C` citizenship
    (same groups + Not stated; total `T2_1TC`).
  - Theme 2 Table 2 "Usually resident population by ethnic or cultural background" `T2_2*` (White Irish, White
    Irish Traveller, Other White, Black or Black Irish, Asian or Asian Irish, Other, Not stated; total `T2_2T`).
  - Theme 2 Table 4 "Population by religion" `T2_4*` (Catholic, Other religion, No religion, Not stated; total
    `T2_4T`).
- **Files**:
{files}
- Transform: `pipeline/transform_cso_ireland.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls, files = [], []
    for name, desc in FILES.items():
        r = requests.get(BASE + name, headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
        r.raise_for_status()
        if name.endswith(".csv") and not r.content.startswith(b"GUID,GEOGID,GEOGDESC,"):
            raise ValueError(f"{name}: unexpected content")
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        urls.append(f"  - {BASE}{name} ({desc})")
        files.append(f"  - `{name}` ({len(r.content)} bytes, SHA-256 {sha})")
        print(name, len(r.content), "bytes")
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, urls="\n".join(urls), date=dt.date.today().isoformat(), licence=LICENCE,
                         files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
