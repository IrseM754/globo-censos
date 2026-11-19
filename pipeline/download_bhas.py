"""Download Census 2013 Book 2 tables of Bosnia and Herzegovina (BHAS, popis.gov.ba, no key).

Bosnian/English edition of the ethnicity, religion and mother tongue tables, saved as-is to
data/raw/bih/bhas_census2013/ with a SOURCE.md. The licence is not stated, so the workbooks are
not versioned (.gitignore; CLAUDE.md "Año y procedencia"); their SHA-256 are recorded in SOURCE.md.

Usage: python download_bhas.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.popis.gov.ba/popis2013/doc/Knjiga2/BOS/"
PAGE = "https://www.popis.gov.ba/popis2013/knjige.php?id=2"
OUT_DIR = schema.RAW_DIR / "bih" / "bhas_census2013"
TABLES = {
    "K2_T1_B": "ethnicity/national affiliation, detailed classification, BiH",
    "K2_T2_B": "ethnicity/national affiliation and sex, by entity and canton",
    "K2_T2-1_B": "ethnicity/national affiliation, by municipality",
    "K2_T5_B": "religion and sex, by entity and canton",
    "K2_T5-1_B": "religion, by municipality",
    "K2_T6_B": "mother tongue and sex, by entity and canton",
    "K2_T6-1_B": "mother tongue, by municipality",
}

SOURCE_MD = """# BHAS — Census of Population, Households and Dwellings in Bosnia and Herzegovina 2013, Book 2 (ethnicity, religion, mother tongue)

- **URL**: {base}<table>.xlsx (Bosnian/English edition; listed at {page})
- **Download date**: {date}
- **Licence**: not stated on the download page (Agency for Statistics of Bosnia and Herzegovina, BHAS).
  Shown citing the source; permission to be requested before launch (Phase 7).
- **Raw files not versioned** (licence not stated; CLAUDE.md "Año y procedencia"): regenerate with
  `pipeline/download_bhas.py`. Earlier commits of this repository still contain them.
- **Reference year**: 2013 (census reference date 15 October 2013; results published 30 June 2016).
  The Republika Srpska authorities did not accept the methodology used to process the published results.
- **Tables**:
{tables}
- **Labels**: bilingual as published (Bosnian, then English). The census was also published in Croatian and
  Serbian editions with the same English labels; `category` keeps the Bosnian-edition label (Q13).
- **Geography**: BiH (NUTS0 BA), entities and Brčko District (NUTS2 BA01 Federation of BiH, BA02 Republika Srpska,
  BA03 Brčko District), cantons of the Federation and municipalities (not used yet: no geometry).
- **Use**: `pipeline/transform_bhas_bih.py` -> `data/processed/bih_bhas_census2013.csv` (rows "Total" of the
  entity/canton tables T2, T5, T6).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for table, desc in TABLES.items():
        r = requests.get(BASE + table + ".xlsx", headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{table}: response is not an xlsx file")
        (OUT_DIR / f"{table}.xlsx").write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{table}.xlsx`: {desc} ({len(r.content)} bytes, SHA-256 {sha})")
        print(table, len(r.content), "bytes", sha)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(base=BASE, page=PAGE, date=dt.date.today().isoformat(), tables="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
