"""Download the Swiss Structural Survey (Strukturerhebung / Relevé structurel) tables of the Federal Statistical
Office (FSO/BFS) with main languages and religious affiliation by major region (Grossregion) and canton.

The FSO publishes them as Excel files (one sheet per year since 2010) in its asset store (DAM). Each table is looked
up by its FSO order number through the public DAM API, which also returns its terms of use; the German edition
(`je-d-...`, used for the original category names) and the French edition (`je-f-...`, same figures, kept for
checking) are saved as-is to data/raw/switzerland/bfs_structural_survey/ with a SOURCE.md (SHA-256 recorded).

Terms: the assets carry the FSO code OPEN-BY ("Open use. Must provide the source"), checked here, so the raw files
are versioned.

Usage: python download_bfs_switzerland_se.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

DAM = "https://dam-api.bfs.admin.ch/hub/api/dam/assets"
OUT_DIR = schema.RAW_DIR / "switzerland" / "bfs_structural_survey"
HEADERS = {"User-Agent": "census-globe-pipeline"}
# file stem -> FSO order number without the language letter
TABLES = {"languages": "01.08.01.02", "religion": "01.08.02.02"}
LANGS = ("d", "f")

SOURCE_MD = """# FSO — Structural Survey: main languages and religious affiliation by major region and canton (Federal Statistical Office, Switzerland)

- **Tables** (Excel, one sheet per year 2010–latest; looked up by FSO order number via the DAM API `{dam}?orderNr=<n>`):
{tables}
- **Download date**: {date}
- **Licence / terms**: FSO terms of use, code **OPEN-BY** on each asset ("Open use. Must provide the source").
  Source to cite: Federal Statistical Office (FSO), Structural Survey (SE). Raw files versioned.
- **Survey**: the Structural Survey is an annual **sample survey** (about 200 000 persons) of the permanent resident
  population aged 15 or over living in private households (diplomats, international civil servants, their families
  and persons in collective households excluded). Figures are weighted extrapolations with a published 95 %
  confidence interval (± %); "( )" marks extrapolations from 49 or fewer observations; "X" = 4 or fewer
  observations, not published (data protection).
- **Main languages**: respondents could name up to three main languages, so the language columns add up to more
  than the population.
- **Religious affiliation**: one answer per person; the eight columns add up to the total.
- **Geography**: Switzerland, the 7 major regions (= NUTS 2) and the 26 cantons (= NUTS 3).
- **Files**:
{files}
- Transform: `pipeline/transform_bfs_switzerland_se.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files, tables = [], []
    for stem, number in TABLES.items():
        for lang in LANGS:
            order = f"je-{lang}-{number}"
            r = requests.get(DAM, params={"orderNr": order, "limit": 5}, headers=HEADERS, timeout=120)
            r.raise_for_status()
            data = r.json()["data"]
            if len(data) != 1:
                raise ValueError(f"{order}: {len(data)} assets")
            asset = data[0]
            terms = [t["code"] for t in asset["description"]["categorization"].get("termsOfUse", [])]
            if terms != ["OPEN-BY"]:
                raise ValueError(f"{order}: terms of use {terms}")
            master = next(link["href"] for link in asset["links"] if link["rel"] == "master")
            title = asset["description"]["titles"]["main"]
            r = requests.get(master, headers=HEADERS, timeout=300)
            r.raise_for_status()
            if not r.content.startswith(b"PK"):
                raise ValueError(f"{order}: not an xlsx file")
            name = f"{stem}.{lang}.xlsx"
            (OUT_DIR / name).write_bytes(r.content)
            files.append(f"  - `{name}` ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
            tables.append(f"  - `{order}` \"{title}\" (asset {asset['ids']['damId']}, published "
                          f"{asset['bfs']['embargo'][:10]}): {master}")
            print(name, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(dam=DAM, tables="\n".join(tables), date=dt.date.today().isoformat(),
                         files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
