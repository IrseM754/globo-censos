"""Download the Montenegrin 2011 census tables on ethnicity, mother tongue, religion and citizenship (MONSTAT, no
key), for the timeline (QUESTIONS.md Q84).

Page "Census 2011 data - Municipalities" (https://www.monstat.org/eng/page.php?id=394): tables O17 (ethnicity),
O18 (mother tongue), O19 (religion) and O10 (citizenship), each for Montenegro and its 21 municipalities of 2011,
bilingual (Montenegrin / English). Saved as-is to data/raw/crna_gora/monstat_census2011_timeline/ with a SOURCE.md.
Not versioned (no clear reuse licence; QUESTIONS.md Q14 = B, as for the 2023 census): regenerate with this script.

Usage: .venv\\Scripts\\python.exe pipeline/download_monstat_montenegro_census2011_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.monstat.org/eng/page.php?id=394"
BASE = "https://www.monstat.org/userfiles/file/popis2011/PODACI%20OPSTINE/"
OUT_DIR = schema.RAW_DIR / "crna_gora" / "monstat_census2011_timeline"
FILES = {   # local name: (file on the site, title)
    "O17_ethnicity.xls": ("tabela%20O17.xls", "Table O17. Population by ethnicity per municipalities"),
    "O18_mother_tongue.xls": ("tabela%20O18.xls", "Table O18. Population by mother tongue per municipalities"),
    "O19_religion.xls": ("tabela%20O19.xls", "Table O19. Population by religion, per municipalities"),
    "O10_citizenship.xls": ("tabela%20O10.xls", "Table O10. Population of Montenegro by citizenship and by municipality"),
}

SOURCE_MD = """# MONSTAT — 2011 Census of Population, Households and Dwellings: ethnicity, mother tongue, religion, citizenship by municipality (timeline)

- **Publisher**: Statistical Office of Montenegro (MONSTAT).
- **Page**: {page} ("Census 2011 data - Municipalities"; tables in Excel, bilingual Montenegrin / English).
- **Download date**: {date}
- **Raw files not versioned** (no clear reuse licence; QUESTIONS.md Q14 = B): regenerate with
  `pipeline/download_monstat_montenegro_census2011_timeline.py`. Only aggregated figures are shown, citing MONSTAT.
- **Licence**: no reuse licence stated (as for the 2023 census). Source cited as: Statistical Office of Montenegro
  (MONSTAT), Census 2011.
- **Reference date**: 1 April 2011, 00:00 (census moment).
- **Files** (saved as published):
{files}
- **Use**: older figures for the timeline (QUESTIONS.md Q84); only the row "Crna Gora / Montenegro" is used, as for
  2023. Transform: `pipeline/transform_monstat_montenegro_census2011_timeline.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, (remote, title) in FILES.items():
        r = requests.get(BASE + remote, timeout=120, headers={"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"})
        r.raise_for_status()
        if not r.content.startswith(bytes.fromhex("d0cf11e0")):
            raise ValueError(f"{remote}: not an Excel 97 workbook")
        (OUT_DIR / name).write_bytes(r.content)
        lines.append(f"  - `{name}` — {title}; {BASE}{remote} ({len(r.content)} bytes, "
                     f"SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(name, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(page=PAGE, date=dt.date.today().isoformat(),
                                                        files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
