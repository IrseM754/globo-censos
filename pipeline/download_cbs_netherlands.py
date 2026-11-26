"""Download the Netherlands' population by nationality and by country of birth at 1 January (CBS StatLine), newest year.

Newest official figures for the Netherlands (QUESTIONS.md Q58): the municipal population registers (BRP) as
published by Statistics Netherlands (CBS) in two open StatLine tables, OData API (no key):
  85644NED  Bevolking; geslacht, leeftijd, nationaliteit en regio, 1 januari
  85458NED  Bevolking; herkomstland, geboorteland, leeftijd, regio, 1 januari
Both sexes, all ages, newest period, every region the tables publish (the Netherlands, the 4 parts of the country,
the 12 provinces, the 40 COROP regions and the municipalities). The English editions of the national tables
(85510ENG, 85384ENG; same dimension codes) are downloaded for their English category labels only.

Usage:  .venv\\Scripts\\python.exe pipeline/download_cbs_netherlands.py
Writes data/raw/nederland/cbs_statline/<table>.data.json (observations as served, all pages joined),
<table>.<dimension>.json (dimension code lists) and SOURCE.md (SHA-256 of every file).
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "nederland" / "cbs_statline"
API = "https://opendata.cbs.nl/ODataApi/odata"
FEED = "https://opendata.cbs.nl/ODataFeed/odata"
# table -> (category dimensions, English table with the same codes, its dimensions with English labels)
TABLES = {
    "85644NED": (["Nationaliteit"], "85510ENG", ["Nationality"]),
    "85458NED": (["Herkomstland", "Geboorteland"], "85384ENG", ["CountryOfOrigin", "CountryOfBirth"]),
}
TOTAL_SEX = "T001038"   # Totaal mannen en vrouwen
TOTAL_AGE = "10000"     # Totaal

SOURCE_MD = """# CBS (Statistics Netherlands) — population by nationality and by country of birth / origin, 1 January {year}

- **Publisher**: Centraal Bureau voor de Statistiek (CBS), StatLine.
- **Tables** (OData: {api}/<table>, observations from {feed}/<table>/TypedDataSet):
  - 85644NED — Bevolking; geslacht, leeftijd, nationaliteit en regio, 1 januari
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/85644NED/table)
  - 85458NED — Bevolking; herkomstland, geboorteland, leeftijd, regio, 1 januari
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/85458NED/table)
  - 85510ENG, 85384ENG — English editions of the national tables (same codes), for the English labels only.
- **Selection**: Geslacht = {sex} (men and women), Leeftijd = {age} (all ages), Perioden = {period}; all regions.
- **Download date**: {today}
- **Reference date**: 1 January {year} (newest period of both tables on the download date).
- **Universe**: population registered in the municipal personal records database (BRP) on 1 January.
- **Licence**: CC BY 4.0 (CBS open data, https://www.cbs.nl/en-gb/about-us/website/copyright).
- **Concepts** (CBS): *herkomstland* (country of origin) is the person's own country of birth if born abroad,
  otherwise the mother's, or else the father's country of birth if born abroad; for persons born abroad it is
  therefore their country of birth.
- **Files** (SHA-256):
{files}
"""


def get(url: str, params: dict | None = None) -> dict:
    r = requests.get(url, params=params, timeout=300)
    r.raise_for_status()
    return r.json()


def dimension(table: str, dim: str) -> list[dict]:
    return get(f"{API}/{table}/{dim}", {"$format": "json"})["value"]


def observations(table: str, period: str) -> list[dict]:
    """Every observation of the period for both sexes and all ages, following the feed's next links."""
    flt = f"Perioden eq '{period}' and Geslacht eq '{TOTAL_SEX}' and Leeftijd eq '{TOTAL_AGE}'"
    url, params, rows = f"{FEED}/{table}/TypedDataSet", {"$format": "json", "$filter": flt}, []
    while url:
        page = get(url, params)
        rows += page["value"]
        url, params = page.get("odata.nextLink"), None
    return rows


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files, periods = [], set()
    for table, (dims, english, english_dims) in TABLES.items():
        period = max(p["Key"] for p in dimension(table, "Perioden"))
        periods.add(period)
        for dim in dims + ["RegioS"]:
            files.append(write(OUT / f"{table}.{dim}.json", dimension(table, dim)))
        for dim in english_dims:
            files.append(write(OUT / f"{english}.{dim}.json", dimension(english, dim)))
        rows = observations(table, period)
        files.append(write(OUT / f"{table}.data.json", rows))
        print(f"{table}: {len(rows)} observations for {period}")
    if len(periods) != 1:
        raise RuntimeError(f"tables have different newest periods: {sorted(periods)}")
    period = periods.pop()
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        year=period[:4], api=API, feed=FEED, sex=TOTAL_SEX, age=TOTAL_AGE, period=period,
        today=date.today().isoformat(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
