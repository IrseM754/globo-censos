r"""Download the Eurostat regional population on 1 January (demo_r_pjanaggr3) and write the region totals.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the
most recent official population statistic, as a separate field never mixed with the shares of the map
modes (registers that only count foreign residents need it as context).

demo_r_pjanaggr3 = "Population on 1 January by broad age group, sex and NUTS 3 region" (age = total,
sex = total, unit = number), published in the current NUTS classification (NUTS 2024) for NUTS 0, 1, 2
and 3. Only the years from 2022 are downloaded; each region keeps its latest published year (a country
whose newest figure is older keeps that year, shown with it). Codes that are not regions of the
NUTS 2024 catalogue (EU aggregates, extra-regio "ZZ" units) and NUTS 1 are dropped.

Writes:
  data/raw/europa/eurostat_demo_r_pjanaggr3/demo_r_pjanaggr3.json   JSON-stat as downloaded (+ SOURCE.md)
  data/processed/population/europa_eurostat_demo_r_pjanaggr3.csv    region_id, level, boundary_version,
                                                                    year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_eurostat_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

DATASET = "demo_r_pjanaggr3"
SOURCE_ID = f"europa/eurostat_{DATASET}"
URL = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{DATASET}"
PARAMS = {"format": "JSON", "lang": "EN", "age": "TOTAL", "sex": "T", "unit": "NR", "sinceTimePeriod": "2022"}
RAW = schema.RAW_DIR / "europa" / f"eurostat_{DATASET}"
RAW_FILE = RAW / f"{DATASET}.json"
POPULATION_DIR = schema.PROCESSED_DIR / "population"
OUT = POPULATION_DIR / f"europa_eurostat_{DATASET}.csv"
BOUNDARY_VERSION = "NUTS2024"
LEVELS = {2: "NUTS0", 4: "NUTS2", 5: "NUTS3"}
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

SOURCE_MD = """# Eurostat — {dataset}: Population on 1 January by broad age group, sex and NUTS 3 region

- **URL**: {url}?format=JSON&lang=EN&age=TOTAL&sex=T&unit=NR&sinceTimePeriod=2022
- **Download date**: {downloaded} (dataset updated by Eurostat on {updated})
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: population on 1 January; latest year published: {latest} (each region keeps its latest
  published year, from 2022 on).
- **Variable**: total population (age = total, sex = total, unit = number). Shown as the region's total
  population in the tooltip and panel (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the shares of the
  map modes.
- **Classification**: NUTS 2024 codes as published (`boundary_version` `NUTS2024`), levels NUTS 0, 2 and 3;
  codes outside the NUTS 2024 catalogue (aggregates, extra-regio) and NUTS 1 are dropped.
- **File**: `{dataset}.json` (JSON-stat, {size} bytes, SHA-256 {sha}). Reproduce:
  `pipeline/download_eurostat_population.py` → `data/processed/population/europa_eurostat_{dataset}.csv`.
"""


def download() -> dict:
    r = requests.get(URL, params=PARAMS, timeout=300)
    r.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    RAW_FILE.write_bytes(r.content)
    return r.json()


def parse(stat: dict, catalog: set[str]) -> pd.DataFrame:
    """Latest published year per region of the NUTS 2024 catalogue (JSON-stat 2.0 with one value per geo x time)."""
    dims = stat["id"]
    sizes = stat["size"]
    index = {d: stat["dimension"][d]["category"]["index"] for d in dims}
    for d, n in zip(dims, sizes):
        if d not in ("geo", "time") and n != 1:
            raise SystemExit(f"{DATASET}: dimension {d} has {n} categories, expected 1")
    geo_pos = {v: k for k, v in index["geo"].items()}
    time_pos = {v: k for k, v in index["time"].items()}
    n_time = sizes[dims.index("time")]
    if dims.index("time") != len(dims) - 1 or dims.index("geo") != len(dims) - 2:
        raise SystemExit(f"{DATASET}: unexpected dimension order {dims}")
    rows = []
    for flat, value in stat["value"].items():
        i = int(flat)
        geo, year = geo_pos[i // n_time], time_pos[i % n_time]
        level = LEVELS.get(len(geo))
        if level is None or geo not in catalog or value is None:
            continue
        rows.append({"region_id": geo, "level": level, "year": int(year), "population": int(value)})
    df = pd.DataFrame(rows)
    df = df.sort_values("year").groupby("region_id", as_index=False).last()
    df["boundary_version"] = BOUNDARY_VERSION
    df["source_id"] = SOURCE_ID
    return df[POP_COLUMNS].sort_values(["level", "region_id"]).reset_index(drop=True)


def nuts2024_catalog() -> set[str]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    return set(cat.loc[cat["boundary_version"] == BOUNDARY_VERSION, "region_id"])


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        stat = json.loads(RAW_FILE.read_text(encoding="utf-8"))
    else:
        stat = download()
        raw = RAW_FILE.read_bytes()
        (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
            dataset=DATASET, url=URL, downloaded=dt.date.today().isoformat(), updated=stat.get("updated", "?")[:10],
            latest=max(stat["dimension"]["time"]["category"]["index"]), size=len(raw),
            sha=hashlib.sha256(raw).hexdigest()), encoding="utf-8")
    df = parse(stat, nuts2024_catalog())
    POPULATION_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} regions, years {df['year'].value_counts().sort_index().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
