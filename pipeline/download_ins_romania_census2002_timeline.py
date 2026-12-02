"""Download the Romanian 2002 census figures on ethnicity by county (INS), for the timeline (QUESTIONS.md Q84).

The 2002 census (Recensamantul Populatiei si Locuintelor, 18-27 March 2002) published its county tables on
ethnicity, mother tongue and religion (insse.ro/cms/files/RPL2002INS/vol1, vol4, vol5) only as scanned page images
(PDF with a CCITT image per page and no text layer), so they cannot be read without OCR, which this project does
not use (no figure may be typed or guessed). The only machine-readable official table with 2002 figures by county
found is table 1 of volume II of the 2011 census final results (INS):
  "1. POPULATIA DUPA ETNIE LA RECENSAMINTELE DIN PERIOADA 1930-2011 - JUDETE"
  (population by ethnicity at the 1930-2011 censuses, by county), workbook vol2_t1.xls,
which has one row per county and census year, the 2002 row included. Mother tongue and religion for 2002 are
therefore not available.

As for the 2011 and 2021 tables (download_ins_romania*.py), the INS servers reset every connection from this machine,
so the script first tries the official URL and, if that fails, takes the Internet Archive capture of that same URL
(raw bytes, `id_` mode), accepted only if its SHA-1 equals the digest the Archive recorded for the URL
(EXPECTED_SHA1, base32 as in the CDX index). Which route was used is written to SOURCE.md.

Licence: no reuse licence found (as for 2011 and 2021): data shown citing the source, raw workbook not versioned
(.gitignore), permission request listed for Phase 7.

Usage: .venv\\Scripts\\python.exe pipeline/download_ins_romania_census2002_timeline.py
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.recensamantromania.ro/wp-content/uploads/2021/11/"
FILES = {   # file: (Archive capture timestamp, expected SHA-1 in base32)
    "vol2_t1.xls": ("20211231233616", "MZNCTMZFAKHG3W5XDISBIGVF5FDU4SSH"),
}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "romania" / "ins_census2002_timeline"
UA = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# INS — Population and Housing Census 2002 (RPL 2002): ethnicity by county (timeline)

- **Publisher**: Institutul National de Statistica (INS, National Institute of Statistics, Romania).
- **Table**: "1. Populatia dupa etnie la recensamintele din perioada 1930-2011 - judete" (population by ethnicity at
  the 1930, 1956, 1966, 1977, 1992, 2002 and 2011 censuses, by county), table 1 of volume II ("Populatia stabila
  (rezidenta) - structura etnica si confesionala") of the 2011 census final results, as published by INS on
  recensamantromania.ro. Only the 2002 rows are used.
- **Why this table**: the 2002 census publications on insse.ro (`cms/files/RPL2002INS/vol1`, `vol4`, `vol5`: tables
  on ethnicity, mother tongue and religion by county) are scanned page images without a text layer; figures are
  never typed from images or read by OCR in this project, so mother tongue and religion for 2002 are not available.
- **Files** (official URL; how each was obtained in the last run):
{files}
- **Download date**: {date}
- **How**: the INS servers reset every connection from the machine running the pipeline, so the script falls back
  to the Internet Archive capture of the same official URL (raw bytes) and accepts it only if its SHA-1 equals the
  digest the Archive recorded for that URL.
- **Licence**: no reuse licence found; treated as unclear (CLAUDE.md): figures shown citing the source, raw files
  not versioned (regenerate with `pipeline/download_ins_romania_census2002_timeline.py`).
- **Reference date**: 18 March 2002 (census moment; stable population).
- **Layout**: one sheet; for each county (and ROMANIA) a name row followed by one row per census year; columns =
  total and ethnic groups (harmonised over 1930-2011, with footnotes: "Sarbi, Croati, Sloveni" excludes Slovenes
  only in 2011); "-" = zero, "*" = fewer than 3 cases (not shown).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_ins_romania_census2002_timeline.py`.
"""


def sha1_b32(b: bytes) -> str:
    return base64.b32encode(hashlib.sha1(b).digest()).decode()


def fetch(name: str) -> tuple[bytes, str]:
    url = BASE + name
    ts, expected = FILES[name]
    try:
        r = requests.get(url, timeout=60, headers=UA)
        r.raise_for_status()
        if r.content.startswith(bytes.fromhex("d0cf11e0")):
            return r.content, "official URL"
    except requests.RequestException:
        pass
    r = requests.get(ARCHIVE.format(ts=ts, url=url), timeout=300, headers=UA)
    r.raise_for_status()
    if sha1_b32(r.content) != expected:
        raise ValueError(f"{name}: Archive capture digest {sha1_b32(r.content)} != {expected}")
    return r.content, f"Internet Archive capture {ts} (SHA-1 {expected} checked)"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        content, route = fetch(name)
        (OUT_DIR / name).write_bytes(content)
        lines.append(f"  - {BASE}{name} — {route}; {len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()}")
        print(name, len(content), "bytes,", route)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(files="\n".join(lines), date=dt.date.today().isoformat()),
                                       encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
