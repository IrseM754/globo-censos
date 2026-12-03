"""Download Census 2002 tables from the Statistical Office of Slovenia (SURS, SiStat PxWeb API, no key).

Slovenia's 2011 and 2021 censuses were register-based and did not collect ethnic
affiliation, religion or mother tongue; the most recent official figures for those
variables are from the 2002 census. Each table is saved as JSON-stat2 (all cells)
plus its PxWeb metadata, together with a SOURCE.md, in data/raw/eslovenia/surs_census2002/.

Usage: python download_surs.py            (all tables in TABLES)
       python download_surs.py 05W2209S   (selected tables)
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://pxweb.stat.si/SiStatData/api/v1/en/Data/"
OUT_DIR = schema.RAW_DIR / "eslovenia" / "surs_census2002"
HEADERS = {"User-Agent": "census-globe-pipeline"}

# table id -> (geography, variable described by SURS)
TABLES = {
    "05W2209S": ("statistical regions", "ethnic affiliation (detailed)"),
    "05W2210S": ("statistical regions", "religion (detailed)"),
    "05W2207S": ("statistical regions", "mother tongue"),
    "05W2211S": ("statistical regions", "language of conversation in the family"),
    "05W1002S": ("municipalities (193, 2002)", "ethnic affiliation (Slovenes / others only)"),
    "05W1006S": ("municipalities (193, 2002)", "religion"),
    "05W1007S": ("municipalities (193, 2002)", "mother tongue"),
    # Census 2002 population recalculated to the 210 municipalities of 1 January 2007:
    # used only to derive (and check) which 2002 municipality each post-2002 municipality
    # was split from, so that 2002 municipalities can be summed into current NUTS3 regions.
    "0558601S": ("municipalities as of 1 January 2007 (211 incl. Slovenia), recalculated",
                 "population by sex and age groups (correspondence check only)"),
    # Half-yearly population by municipality, totals only, 2010H1-2015H2: documents which 2007
    # municipality the two later municipalities were split from (Mirna 2012, Ankaran 2015).
    "05C4004S": ("municipalities (213, current), selection: total sex and age, 2010H1-2015H2",
                 "population (correspondence check only)"),
}
# Tables downloaded with a partial selection instead of all cells: {table: {variable: values}};
# variables not listed are downloaded in full.
SELECT = {
    "05C4004S": {
        "SPOL": ["0"],
        "STAROST": ["0"],
        "POLLETJE": [f"{y}H{h}" for y in range(2010, 2016) for h in (1, 2)],
    },
}

SOURCE_MD = """# SURS — Census 2002 (Statistical Office of the Republic of Slovenia, SiStat)

- **API**: {api}<table>.px (PxWeb v1; metadata via GET, data via POST with all values selected, format json-stat2)
- **Download date**: {date}
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference year**: 2002 (Census 2002, reference date 31 March 2002). The 2011 and 2021 censuses were
  register-based and did not collect ethnic affiliation, religion or language.
- **Tables**:
{tables}
- **Geography**: statistical regions as of 2002 (12; names differ from today for Spodnjeposavska → Posavska and
  Notranjsko-kraška → Primorsko-notranjska, and some municipalities moved between regions in 2015, so 2002
  regions are not identical to NUTS2024 NUTS3); municipalities as of 2002 (193).
- **Use** (`pipeline/transform_surs_slovenia.py` -> `data/processed/slovenija_surs_census2002.parquet`): the four
  regional tables only. A 2002 region is used for religion, mother tongue and language of conversation when its
  2002 population equals the 2002 population of the current NUTS3 territory (0558601S summed by NUTS 2024 via
  the official LAU 2024 -> NUTS 2024 table; Mirna and Ankaran, created after 2007, were split from Trebnje and
  Koper in the same NUTS3, checked with 05C4004S). 8 of 12 regions qualify (all except Savinjska, Zasavska,
  Posavska, Osrednjeslovenska). Ethnicity uses all 12 regions, labelled "2002 statistical regions".
  Confidential cells ('z') -> 'no data' for that region and variable; '-' = 0.
- **Files**: `<table>.json` (JSON-stat2 data), `<table>.meta.json` (PxWeb metadata, English labels) and
  `<table>.meta.sl.json` (same metadata with the original Slovenian labels). Reproduce:
  `pipeline/download_surs.py`.
"""


def download(table: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meta = requests.get(API + table + ".px", headers=HEADERS, timeout=120)
    meta.raise_for_status()
    (OUT_DIR / (table + ".meta.json")).write_bytes(meta.content)
    meta_sl = requests.get(API.replace("/v1/en/", "/v1/sl/") + table + ".px", headers=HEADERS, timeout=120)
    meta_sl.raise_for_status()
    (OUT_DIR / (table + ".meta.sl.json")).write_bytes(meta_sl.content)
    sel = SELECT.get(table, {})
    query = {
        "query": [
            {"code": v["code"], "selection": (
                {"filter": "item", "values": sel[v["code"]]} if v["code"] in sel
                else {"filter": "all", "values": ["*"]})}
            for v in meta.json()["variables"]
        ],
        "response": {"format": "json-stat2"},
    }
    r = requests.post(API + table + ".px", json=query, headers=HEADERS, timeout=300)
    r.raise_for_status()
    json.loads(r.content)  # fail loudly if the response is not JSON
    out = OUT_DIR / (table + ".json")
    out.write_bytes(r.content)
    print(out, len(r.content), "bytes")
    return out


def write_source_md() -> None:
    lines = "\n".join(
        "  - `{}`: {}, by {}".format(t, var, geo) for t, (geo, var) in TABLES.items()
    )
    text = SOURCE_MD.format(api=API, date=dt.date.today().isoformat(), tables=lines)
    (OUT_DIR / "SOURCE.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    for t in sys.argv[1:] or list(TABLES):
        download(t)
    write_source_md()
