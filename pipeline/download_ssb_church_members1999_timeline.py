"""Download Norway's members of the Church of Norway in 1999 (SSB) and the population it is a percentage of.

Timeline, value at 2000 (QUESTIONS.md Q125): the last official figure up to 2000 for religion in Norway. StatBank
has members of the Church of Norway only from 2005 (table 06929) and by municipality from 2015 (table 12026, the
current figure, download_ssb_religious_communities.py), so the 1999 figure comes from SSB's archived release
"Trus- og livssynssamfunn utanfor Den norske kyrkja, 1. januar 2000" (published 4 October 2000):

  tab-2000-10-04-02.html  Tabell 2 "Den norske kyrkja. Kyrkjelege handlingar og talet på medlemmer i Den norske
                          kyrkja, etter bispedøme. 1995-1999": members of the Church of Norway at 1 July 1999 and
                          "Prosent av befolkninga", whole country and the eleven dioceses
  07459_1999.json         StatBank table 07459, population of the whole country at 1 January 1999: the population
                          that reproduces the published percentage (86.2), checked by the transform

Usage:  .venv\\Scripts\\python.exe pipeline/download_ssb_church_members1999_timeline.py
Writes data/raw/norge/ssb_church_members1999_timeline/ + SOURCE.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

OUT_DIR = schema.RAW_DIR / "norge" / "ssb_church_members1999_timeline"
RELEASE = "https://www.ssb.no/kultur-og-fritid/statistikker/trosamf/arkiv/2000-10-04"
API = "https://data.ssb.no/api/v0/en/table/07459"
QUERY = {"query": [{"code": "Region", "selection": {"filter": "vs:Landet", "values": ["0"]}},
                   {"code": "ContentsCode", "selection": {"filter": "item", "values": ["Personer1"]}},
                   {"code": "Tid", "selection": {"filter": "item", "values": ["1999"]}}],
         "response": {"format": "json-stat2"}}
FILES = {"tab-2000-10-04-02.html": "https://www.ssb.no/a/static/trosamf/tab-2000-10-04-02.html",
         "07459_1999.json": API}

SOURCE_MD = """# SSB (Statistics Norway) — members of the Church of Norway, 1 July 1999 (timeline)

- **Publisher**: Statistisk sentralbyrå (SSB). Table 2 gives its source as "Norsk samfunnsvitenskapelig
  datatjeneste og Kyrkjerådet" (the Church's membership register).
- **Where**: archived release "Trus- og livssynssamfunn utanfor Den norske kyrkja, 1. januar 2000", published
  4 October 2000 (""" + RELEASE + """), Tabell 2 "Den norske kyrkja. Kyrkjelege handlingar og talet på medlemmer i
  Den norske kyrkja, etter bispedøme. 1995-1999" (static HTML, ISO-8859-1); population from StatBank table 07459
  "Population, by sex and one-year age groups (M)" (PxWeb API v0, POST query, json-stat2, English edition: the
  whole country, sex and age eliminated, contents "Persons", year 1999 = 1 January 1999).
- **Reference date**: members of the Church of Norway at 1 July 1999; population at 1 January 1999 (the population
  that reproduces the published "Prosent av befolkninga", 86.2).
- **Download date**: {date}
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens); raw files versioned.
- **Files** (saved as downloaded):
{files}
- **Used for** (`pipeline/transform_ssb_church_members1999_timeline.py`): `national_church_membership`, Norway
  (NUTS 0) only: the dioceses are not regions of the map.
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
