"""Download Denmark's members of the National Church (Folkekirken) at 1 January 2000 (DST) and the population.

Timeline, value at 2000 (QUESTIONS.md Q125): StatBank has membership of the National Church only from 2007 (KM1,
KM5; the current figures, download_dst_church_membership.py), so the 2000 figure comes from Statistics Denmark's
release "Nyt fra Danmarks Statistik" no. 225 of 8 June 2000, "Kirkestatistik 1999":

  NR225.pdf           table "Folkekirkens medlemmer og de kirkelige handlinger": "Folkekirkemedlemmer", row
                      "1. januar 2000", count ("Antal i alt") and percentage of the whole population ("Hele landet")
  BEFOLK1_2000.json   StatBank table BEFOLK1, population at 1 January 2000 (sex, age and marital status
                      eliminated): the population that reproduces the published percentage (85.1), checked by the
                      transform

Usage:  .venv\\Scripts\\python.exe pipeline/download_dst_church2000_timeline.py
Writes data/raw/danmark/dst_church2000_timeline/ + SOURCE.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

OUT_DIR = schema.RAW_DIR / "danmark" / "dst_church2000_timeline"
API = "https://api.statbank.dk/v1/data"
QUERY = {"table": "BEFOLK1", "format": "JSONSTAT", "lang": "da", "variables": [{"code": "Tid", "values": ["2000"]}]}
FILES = {"NR225.pdf": "https://www.dst.dk/pukora/epub/Nyt/2000/NR225.pdf",
         "BEFOLK1_2000.json": API}

SOURCE_MD = """# DST (Statistics Denmark) — members of the National Church (Folkekirken), 1 January 2000 (timeline)

- **Publisher**: Danmarks Statistik (DST).
- **Where**: "Nyt fra Danmarks Statistik" no. 225, 8 June 2000, "Kirkestatistik 1999" (PDF with a text layer,
  https://www.dst.dk/nytudg/676), table "Folkekirkens medlemmer og de kirkelige handlinger"; population from
  StatBank table BEFOLK1 "Befolkningen 1. januar efter køn, alder, civilstand og tid" (API
  https://api.statbank.dk/v1/data, POST, JSON-stat, lang=da; year 2000, every other variable eliminated).
- **Reference date**: 1 January 2000 (members of the National Church as recorded in the Central Person Register,
  CPR; population of the same day).
- **Download date**: {date}
- **Licence**: DST open data, free reuse with source attribution (Creative Commons Attribution 4.0,
  https://www.dst.dk/en/OmDS/omdatabanken/licens); raw files versioned.
- **Files** (saved as downloaded):
{files}
- **Used for** (`pipeline/transform_dst_church2000_timeline.py`): `national_church_membership`, Denmark (NUTS 0)
  only: the release gives percentages, not counts, for Copenhagen, the capital region, the other islands and
  Jutland, which are not regions of the map.
"""


def fetch(url: str) -> bytes:
    if url != API:
        return tl.get(url)
    r = requests.post(url, json=QUERY, headers={"User-Agent": tl.USER_AGENT}, timeout=120)
    r.raise_for_status()
    return r.content


def main() -> int:
    tl.download(OUT_DIR, FILES, SOURCE_MD, fetch=fetch)
    return 0


if __name__ == "__main__":
    sys.exit(main())
