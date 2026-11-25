"""Download the Montenegrin 2023 census release tables used by the pipeline (MONSTAT, no key).

Final results page: https://www.monstat.org/eng/page.php?id=1990&pageid=1758 (English) and
https://www.monstat.org/cg/page.php?id=2282&pageid=1992 (Montenegrin). Release II (ethnicity,
religion, mother tongue, language usually spoken) and release III (citizenship), each in the
Montenegrin original (_CG) and the English edition (_ENG), saved as-is to
data/raw/crna_gora/monstat_census2023/ with a SOURCE.md (SHA-256 recorded). Not versioned (no clear reuse licence; CLAUDE.md, QUESTIONS.md Q14): regenerate with this script.

Usage: python download_monstat_montenegro.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.monstat.org/uploads/files/popis%202021/saopstenja/"
PAGE_EN = "https://www.monstat.org/eng/page.php?id=1990&pageid=1758"
PAGE_CG = "https://www.monstat.org/cg/page.php?id=2282&pageid=1992"
OUT_DIR = schema.RAW_DIR / "crna_gora" / "monstat_census2023"
FILES = {f"release_{n}_{lang}.xlsx": f"TABELA_Popis%20stanovnistva%202023%20{n}_{lang}.xlsx"
         for n in ("II", "III") for lang in ("CG", "ENG")}

SOURCE_MD = """# MONSTAT — 2023 Census of Population, Households and Dwellings: final results, releases II and III (Statistical Office of Montenegro)

- **Source pages**: {page_en} (English) · {page_cg} (Montenegrin)
- **Download date**: {date}
- **Raw files not versioned** (no clear reuse licence; QUESTIONS.md Q14 = B): regenerate with
  `pipeline/download_monstat_montenegro.py`. Only aggregated figures are shown, citing MONSTAT.
- **Licence**: no reuse licence is stated on the release pages; the site footer reads "Copyrights © 2025 All
  Rights Reserved by MONSTAT" (checked {date}). The tables are published openly for download. Source cited as:
  Statistical Office of Montenegro (MONSTAT), 2023 Census. Redistribution terms are an open question (QUESTIONS.md Q14).
- **Reference year**: 2023 (census reference moment 31 October 2023, midnight).
- **Files** (saved as published; regenerate with `pipeline/download_monstat_montenegro.py`):
{files}
- **Tables used** (transform: `pipeline/transform_monstat_montenegro.py`); only the column "Montenegro"
  (Crna Gora, whole country) is read, which has no suppressed cells:
  - Release II, Table 1: national, i.e. ethnic affiliation -> `ethnicity` (the sub-row "of which Bokelji" is a
    subset of "Regional affiliation" and is excluded from the partition)
  - Release II, Table 2: religion -> `religion`
  - Release II, Table 3: mother tongue -> `mother_tongue`
  - Release II, Table 4: language usually spoken -> `language_usually_spoken` (sub-row "of which Bokeljski" excluded)
  - Release III, Table 1: citizenship (Montenegrin / Montenegrin and foreign / foreign / stateless / no response) -> `citizenship`
  - Release III, Table 4: foreign citizens by country -> `citizenship_country` = Table 1 with its category
    "Citizenship of foreign country" replaced by the Table 4 countries, which add up exactly to it (46 878;
    checked by the transform). Table 4's "No response" (country of foreign citizenship not stated) is kept
    as "Državljanstvo strane države – bez odgovora" / "Citizenship of foreign country – no response".
- **Labels**: `category` keeps the Montenegrin label of the _CG edition; the English label comes from the same
  cell of the _ENG edition (rows/columns are identical in both editions; checked by the transform).
- **Geography**: Montenegro is a single region at every NUTS level (NUTS2024 ME, ME00, ME000), so the national
  figures are written for NUTS0, NUTS2 and NUTS3. The 25 municipalities (LAU) are in the files but not used yet
  (no LAU geometry).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, path in FILES.items():
        url = BASE + path
        r = requests.get(url, headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
        r.raise_for_status()
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{name}` — {url} ({len(r.content)} bytes, SHA-256 {sha})")
        print(name, len(r.content), "bytes", sha)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page_en=PAGE_EN, page_cg=PAGE_CG, date=dt.date.today().isoformat(),
                         files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
