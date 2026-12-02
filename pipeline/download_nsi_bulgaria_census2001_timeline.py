"""Download the Bulgarian 2001 census tables on ethnic group, mother tongue and religion by district (NSI), for the
timeline (QUESTIONS.md Q84).

NSI's 2001 census pages (www.nsi.bg/Census/, "Окончателни резултати от преброяване 2001") publish, as static HTML,
one table per variable with Bulgaria and its 28 districts (oblasti):
  Ethnos.htm        "Население към 01.03.2001 г. по области и етническа група"
  MotherTongue.htm  "Население към 01.03.2001 г. по области и майчин език"
  Religion.htm      "Население към 01.03.2001 г. по области и вероизповедание"
The English edition (www.nsi.bg/Census_e/, same file names) publishes the same tables with fewer columns (the
smaller groups folded into "Other"); it is saved for the English labels.

Usage:  .venv\\Scripts\\python.exe pipeline/download_nsi_bulgaria_census2001_timeline.py
Writes data/raw/balgariya/nsi_census2001_timeline/{bg,en}_{Ethnos,MotherTongue,Religion}.htm and SOURCE.md.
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

EDITIONS = {"bg": "https://www.nsi.bg/Census/{page}", "en": "https://www.nsi.bg/Census_e/{page}"}
PAGES = ["Ethnos.htm", "MotherTongue.htm", "Religion.htm"]
LICENCE = ("https://www.nsi.bg/en/pages/license-to-use-statistical-information-produced-and-"
           "disseminated-by-the-national-statistical-institute-485")
OUT_DIR = schema.RAW_DIR / "balgariya" / "nsi_census2001_timeline"

SOURCE_MD = """# NSI — Census 2001 final results: population by ethnic group, mother tongue and religion, by district (timeline)

- **Pages**: https://www.nsi.bg/Census/CensusList1.htm (National Statistical Institute, Bulgaria, "Окончателни
  резултати от преброяване 2001" → "Население"): {pages_bg}; English edition: {pages_en}.
- **Download date**: {date}
- **Licence**: {licence} (re-use with the source cited). Source to cite: National Statistical Institute, Census
  2001.
- **Reference date**: 1 March 2001 (census moment).
- **Layout**: one HTML table per page (encoding windows-1251): rows = Bulgaria and the 28 districts; columns = total,
  the categories as published (in Bulgarian), "Не се самоопределя" (do not self-identify) and "Непоказано" (not
  shown). The English edition has the same rows and totals but folds the smaller groups into "Other".
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_nsi_bulgaria_census2001_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=120, headers={"User-Agent": "globo-censos data pipeline"})
            r.raise_for_status()
            if b"<table" not in r.content.lower():
                raise ValueError(f"{url}: no table")
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10)
    raise AssertionError


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = []
    for lang, base in EDITIONS.items():
        for page in PAGES:
            content = get(base.format(page=page))
            name = f"{lang}_{page}"
            (OUT_DIR / name).write_bytes(content)
            files.append(f"  - `{name}` ({len(content)} bytes, {base.format(page=page)}) — "
                         f"{hashlib.sha256(content).hexdigest()}")
            print(name, len(content), "bytes")
            time.sleep(0.5)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(pages_bg=", ".join(EDITIONS["bg"].format(page=p) for p in PAGES),
                         pages_en=", ".join(EDITIONS["en"].format(page=p) for p in PAGES),
                         date=dt.date.today().isoformat(), licence=LICENCE, files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
