"""Download the 2020 U.S. Religion Census (ASARB) county/state workbooks used by the pipeline.

Data page: https://www.usreligioncensus.org/node/1639 (free download, no key). The two workbooks are
saved as-is to data/raw/eeuu/asarb_usrc2020/ with a SOURCE.md (SHA-256 recorded).

The workbooks are NOT versioned (ASARB: "All rights reserved", redistribution not permitted; user
decision QUESTIONS.md Q7 = D: publish the figures citing ASARB, never commit the raw files). They are
listed in .gitignore and regenerated with this script.

Usage: python download_asarb_usrc.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.usreligioncensus.org/node/1639"
BASE = "https://www.usreligioncensus.org/sites/default/files/2023-06/"
FILES = ("2020_USRC_Group_Detail.xlsx", "2020_USRC_Summaries.xlsx")
OUT_DIR = schema.RAW_DIR / "eeuu" / "asarb_usrc2020"

SOURCE_MD = """# ASARB — 2020 U.S. Religion Census: Religious Congregations & Adherents Study

- **Source page**: {page}
- **Download date**: {date}
- **Citation (as requested by ASARB)**: Clifford Grammich, Erica Dollhopf, Mary Gautier, Richard Houseal,
  Dale E. Jones, Alexei Krindatch, Richie Stanley, and Scott Thumma. 2022. 2020 U.S. Religion Census:
  Religious Congregations & Adherents Study. Association of Statisticians of American Religious Bodies.
- **Licence**: Copyright (c) 2022 by the Association of Statisticians of American Religious Bodies (ASARB),
  all rights reserved. The ASARB FAQ allows use of the data in studies, reports or analyses but not
  redistribution or republication. Project decision (QUESTIONS.md Q7 = D): the figures are shown citing
  ASARB; the raw workbooks are **not versioned** (see .gitignore) and are regenerated with
  `pipeline/download_asarb_usrc.py`. Asking ASARB for permission is a Phase 7 task.
- **Reference year**: 2020.
- **Files** (saved as published; not in git):
{files}
- **Sheets used** (transform: `pipeline/transform_asarb_usrc.py`):
  - `2020_USRC_Group_Detail.xlsx`, sheet "2020 Group by County": adherents of each religious group by county
    (FIPS) -> `religious_adherents`, level `county`.
  - same workbook, sheet "2020 Group by State": the same by state -> level `state`.
  - same workbook, sheet "2020 Group by Nation": the same for the whole country (50 states and DC, as published)
    -> level `nation`, region_id `US`.
  - `2020_USRC_Summaries.xlsx`, sheets "2020 County Summary" / "2020 State Summary" / "2020 US Summary": total
    adherents per region, used only to check that the group figures add up exactly to the published total.
- **What the figures are**: adherents of congregations of each reporting group (partly estimated by the
  study itself), **not** the total population; groups that reported congregations but no adherent figure
  are not in the partition (empty cells in the workbook). No "unaffiliated" category is published, and
  none is computed. share = adherents of the group / total adherents published for the region.
- **Geography**: 2020 county FIPS. Connecticut's 8 historical counties no longer exist in the CB2024
  geometry (replaced by 9 planning regions in 2022) and are not re-aggregated: Connecticut counties are
  `no data` at county level (state level is available). Puerto Rico and the island areas are not covered.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        url = BASE + name
        r = requests.get(url, headers={"User-Agent": "census-globe-pipeline"}, timeout=600)
        r.raise_for_status()
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{name}` — {url} ({len(r.content)} bytes, SHA-256 {sha})")
        print(name, len(r.content), "bytes", sha)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
