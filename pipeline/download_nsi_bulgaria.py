"""Download the Bulgarian 2021 census workbooks "Ethnocultural characteristics" (NSI, no key).

Both editions (English and Bulgarian; same figures) are saved as-is to data/raw/balgariya/nsi_census2021/
with a SOURCE.md. The NSI licence forbids disseminating derivative or collective works, so the raw files are
not versioned (.gitignore; CLAUDE.md, restrictive licences); their SHA-256 is recorded in SOURCE.md.

Usage: python download_nsi_bulgaria.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE_EN = "https://www.nsi.bg/en/statistical-data/151/1349"
PAGE_BG = "https://www.nsi.bg/bg/statistical-data/151/1349"
FILES = {
    "Census2021_Ethnocultural_characteristics_EN.xlsx":
        "https://www.nsi.bg/en/file/download/b6f1e478976849e217a6370d9d41c379f7c75b8c",
    "Census2021_Ethnocultural_characteristics_BG.xlsx":
        "https://www.nsi.bg/file/download/d6bebedae9d8dc7824e050bfc47124b402d9129b",
}
LICENCE = ("https://www.nsi.bg/en/pages/license-to-use-statistical-information-produced-and-"
           "disseminated-by-the-national-statistical-institute-485")
OUT_DIR = schema.RAW_DIR / "balgariya" / "nsi_census2021"

SOURCE_MD = """# NSI — Census 2021: ethnocultural characteristics (National Statistical Institute, Bulgaria)

- **URLs** (linked as "Census2021_Ethnocultural characteristics_EN/BG.xlsx" from {page_en} and {page_bg}):
{urls}
- **Download date**: {date}
- **Licence**: NSI "License to use statistical information" ({licence}): free reproduction, dissemination and
  use, including commercial, indicating the source (Source: National Statistical Institute, Census 2021), but
  "You may not disseminate derivative or collective works". Treated as a restrictive licence (CLAUDE.md):
  the data are shown citing the source, the raw workbooks are **not versioned** (regenerate with the script),
  and a permission request is listed for Phase 7.
- **Reference year**: 2021 (census reference date 7 September 2021).
- **Sheets used** (identical layout in both editions):
  - `1` Population by ethnic group, total for the country (extended nomenclature, 19 groups + residuals)
  - `2` Population by ethnic group, statistical regions, districts and municipalities -> `ethnicity`
  - `3` Population by mother tongue, statistical regions, districts and municipalities -> `mother_tongue`
  - `4` Population by religious denomination, statistical regions, districts and municipalities -> `religion`
  Rows are coded by EKATTE: BG (country), BG3/BG4 (NUTS1), BG31... (NUTS2), 3-letter district codes
  (oblasti = NUTS3), 5-character municipality codes (= GISCO LAU 2024 `BG_<code>`). "-" means zero.
  Ethnicity, mother tongue and religion were voluntary questions; the published residual categories
  "Cannot determine", "Don't want to answer" and "Unknown" (persons added from administrative sources with no
  information in the registers used) are kept as published.
- **Labels**: `category` keeps the Bulgarian label (BG edition); the English label of the EN edition goes to
  the .labels_en.json sidecar read by `build_categories.py`.
- **Files** (not versioned):
{files}
- Transform: `pipeline/transform_nsi_bulgaria.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    urls, files = [], []
    for name, url in FILES.items():
        r = requests.get(url, headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{url}: not an xlsx file")
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        urls.append(f"  - {url}")
        files.append(f"  - `{name}` ({len(r.content)} bytes, SHA-256 {sha})")
        print(name, len(r.content), "bytes", sha)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page_en=PAGE_EN, page_bg=PAGE_BG, urls="\n".join(urls), licence=LICENCE,
                         date=dt.date.today().isoformat(), files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
