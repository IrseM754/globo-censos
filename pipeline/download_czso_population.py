"""Download Czechia's population by sex down to the municipalities (ČSÚ DataStat open dataset OBY02A) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): the total population of each region, from the most recent official population
statistic. Since 18 May 2026 ČSÚ no longer issues the publication "Počet obyvatel v obcích k 1. 1." (its last edition
is 1 January 2025); the municipal figures moved to the product 132000 "Obyvatelstvo - stav a věková struktura", served
by the DataStat database. Its open dataset OBY02A "Počet obyvatel podle pohlaví" (population by sex at 1 January,
1 July and 31 December, from 2000, Czechia, cohesion regions, kraje, okresy, ORP and municipalities) is downloaded
whole as CSV from DataStat's open data catalogue, together with the catalogue record (JSON-LD: title, temporal
coverage, terms of use) and the CSV schema.

The CSV is ~195 MB: it is saved gzip-compressed and NOT versioned (.gitignore; regenerate with this script); the
catalogue record and schema are versioned. SHA-256 of the uncompressed CSV in SOURCE.md.

Usage:  .venv\\Scripts\\python.exe pipeline/download_czso_population.py
Writes data/raw/cesko/czso_population/OBY02A.csv.gz, OBY02A.dataset.json, OBY02A.schema.json + SOURCE.md.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "cesko" / "czso_population"
DATASET = "OBY02A"
RECORD = f"https://data.csu.gov.cz/opendata/sady/{DATASET}"
CSV_URL = f"{RECORD}/distribuce/csv"
SCHEMA_URL = f"{RECORD}/schema/csv"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# ČSÚ — Population by sex (DataStat open dataset OBY02A), newest year {end}

- **Publisher**: Český statistický úřad (ČSÚ, Czech Statistical Office), DataStat database, product 132000
  "Obyvatelstvo - stav a věková struktura" (https://csu.gov.cz/produkty/spv_oby02_cr), which replaced the
  publication "Počet obyvatel v obcích k 1. 1." from 18 May 2026 (last edition: 1 January 2025).
- **Dataset**: {title} — {description} (catalogue record {record}; documentation {doc}).
- **URLs**: data {csv_url}; CSV schema {schema_url}.
- **Temporal coverage** (catalogue record): {start} to {end}.
- **Selection**: the whole dataset as published (indicators: population at 1 January, 1 July and 31 December; sex
  total / men / women; every year from 2000; Czechia, cohesion regions, kraje, okresy, ORP and municipalities).
- **Download date**: {today}
- **Licence / terms of use** (catalogue record of the CSV distribution): no copyrighted work, not a database protected
  by copyright or by the sui generis right, no personal data (data.gov.cz terms "neobsahuje autorská díla", "není
  autorskoprávně chráněnou databází", "není chráněna zvláštním právem pořizovatele databáze") → free reuse; source
  cited as ČSÚ.
- **Files**:
  - `{DATASET}.csv.gz` — the CSV as downloaded, gzip-compressed ({mb:.0f} MB uncompressed); NOT versioned (size),
    regenerate with `pipeline/download_czso_population.py`; SHA-256 of the uncompressed CSV: {sha_csv}
  - `{DATASET}.dataset.json` — catalogue record (versioned), SHA-256 {sha_rec}
  - `{DATASET}.schema.json` — CSV schema (versioned), SHA-256 {sha_schema}
- **Used for** (`pipeline/population_czso_czechia.py`): total population at 1 January of the newest year of Czechia
  (NUTS 0), the cohesion regions (NUTS 2), the kraje (NUTS 3) and the municipalities (LAU 2024), shown in the tooltip
  and panel (Phase 0c F2), never mixed with the map shares.
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=900)
    r.raise_for_status()
    return r.content


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rec_bytes = get(RECORD)
    rec = json.loads(rec_bytes.decode("utf-8"))
    (OUT / f"{DATASET}.dataset.json").write_bytes(rec_bytes)
    schema_bytes = get(SCHEMA_URL)
    (OUT / f"{DATASET}.schema.json").write_bytes(schema_bytes)
    data = get(CSV_URL)
    if not data.startswith(b'"Ukazatel"'):
        raise SystemExit(f"{CSV_URL}: unexpected content {data[:80]!r}")
    with gzip.open(OUT / f"{DATASET}.csv.gz", "wb", compresslevel=6) as f:
        f.write(data)
    cover = rec["časové_pokrytí"]
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        DATASET=DATASET, title=rec["název"]["cs"], description=rec["popis"]["cs"], record=RECORD,
        doc=rec.get("dokumentace", ""), csv_url=CSV_URL, schema_url=SCHEMA_URL, start=cover["začátek"],
        end=cover["konec"], today=date.today().isoformat(), mb=len(data) / 1e6, sha_csv=sha(data),
        sha_rec=sha(rec_bytes), sha_schema=sha(schema_bytes)), encoding="utf-8")
    print(f"{DATASET}: {len(data) / 1e6:.0f} MB, coverage {cover['začátek']} - {cover['konec']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
