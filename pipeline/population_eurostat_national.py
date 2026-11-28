r"""National population on 1 January (Eurostat demo_gind) for countries with no newer national figure (F2 field).

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic. The regional dataset demo_r_pjanaggr3 (download_eurostat_population.py)
stops at 1 January 2025, but Eurostat's national demographic balance demo_gind ("Population change - demographic
balance and crude rates at national level", indicator JAN = population on 1 January) already has 1 January 2026
for most countries, as transmitted by the national statistical institutes (several flagged provisional or
estimated; the flags are listed in SOURCE.md).

Written only where it is newer and nothing national is: for each country code of the NUTS 2024 catalogue
  - NUTS 0 gets the newest demo_gind figure if its year is later than the demo_r_pjanaggr3 year of that country;
  - a NUTS 2 or NUTS 3 region that is the whole country (the only region of its level, e.g. CY00, CY000, MT00)
    gets the same figure (same territory, as for Luxembourg); nothing is ever split between regions;
  - any (boundary_version, region_id) already given by a national population file of data/processed/population/
    (all files except the europa_* fallbacks and this one) is skipped, so national figures always win.
On 2026-11-28 this gives Belgium, Greece, Cyprus and Malta at 1 January 2026 (their national offices' newer files
could not be read: Statbel and Malta's NSO refuse scripts, ELSTAT publishes no newer regional stock; Serbia is
covered by population_rzs_serbia.py), and Bosnia and Herzegovina as a whole (BA, which no national file covers: its three
units have their own figures from BHAS, FZS and RZS, never added up). Re-run after adding a national population
file.
Check: Italy's demo_gind 2026 equals ISTAT's POSAS total (58 942 828), as a consistency test (tests).

Writes:
  data/raw/europa/eurostat_demo_gind/demo_gind_jan.json    JSON-stat as downloaded (+ SOURCE.md)
  data/processed/population/eurostat_demo_gind_national.csv   region_id, level, boundary_version, year, population,
                                                              source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_eurostat_national.py [--offline]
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

DATASET = "demo_gind"
SOURCE_ID = f"europa/eurostat_{DATASET}"
URL = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{DATASET}"
PARAMS = {"format": "JSON", "lang": "EN", "indic_de": "JAN", "sinceTimePeriod": "2024"}
RAW = schema.RAW_DIR / "europa" / f"eurostat_{DATASET}"
RAW_FILE = RAW / f"{DATASET}_jan.json"
POPULATION_DIR = schema.PROCESSED_DIR / "population"
OUT = POPULATION_DIR / f"eurostat_{DATASET}_national.csv"
REGIONAL = POPULATION_DIR / "europa_eurostat_demo_r_pjanaggr3.csv"
FALLBACK_PREFIX = "europa_"   # = build_dev_geojson.POPULATION_FALLBACK_PREFIX
BOUNDARY_VERSION = "NUTS2024"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

SOURCE_MD = """# Eurostat — {dataset}: Population change, demographic balance at national level (indicator JAN)

- **URL**: {url}?format=JSON&lang=EN&indic_de=JAN&sinceTimePeriod=2024
- **Download date**: {downloaded} (dataset updated by Eurostat on {updated})
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Variable**: JAN = population on 1 January (national level), total. Shown as the total population of the
  country in the tooltip and panel (Phase 0c F2, QUESTIONS.md Q58.3) only where it is newer than the regional
  dataset demo_r_pjanaggr3 and no national population file gives that region.
- **Latest year**: {latest}. Status flags of the figures written: {flags}.
- **File**: `{file}` (JSON-stat, {size} bytes, SHA-256 {sha}). Reproduce:
  `pipeline/population_eurostat_national.py` → `data/processed/population/eurostat_{dataset}_national.csv`.
"""


def download() -> dict:
    r = requests.get(URL, params=PARAMS, timeout=300)
    r.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    RAW_FILE.write_bytes(r.content)
    return r.json()


def parse(stat: dict) -> dict[str, tuple[int, int, str]]:
    """{geo: (newest year, population, status flag)} from JSON-stat with dimensions (..., geo, time)."""
    dims, sizes = stat["id"], stat["size"]
    if dims[-2:] != ["geo", "time"] or any(n != 1 for d, n in zip(dims, sizes) if d not in ("geo", "time")):
        raise SystemExit(f"{DATASET}: unexpected dimensions {dims} {sizes}")
    geo_pos = {v: k for k, v in stat["dimension"]["geo"]["category"]["index"].items()}
    time_pos = {v: k for k, v in stat["dimension"]["time"]["category"]["index"].items()}
    n_time = sizes[-1]
    status = stat.get("status") or {}
    out: dict[str, tuple[int, int, str]] = {}
    for flat, value in stat["value"].items():
        if value is None:
            continue
        i = int(flat)
        geo, year = geo_pos[i // n_time], int(time_pos[i % n_time])
        if geo not in out or year > out[geo][0]:
            out[geo] = (year, int(value), status.get(flat, ""))
    return out


def build(newest: dict[str, tuple[int, int, str]], regional_years: dict[str, int], catalog: pd.DataFrame,
          national_keys: set[tuple[str, str]]) -> tuple[pd.DataFrame, dict[str, str]]:
    """catalog: NUTS 2024 regions (region_id, level); regional_years: {NUTS 0 code: demo_r_pjanaggr3 year}.
    Returns the rows and {country: status flag} of the countries written."""
    rows, flags = [], {}
    for cc in sorted(catalog.loc[catalog["level"] == "NUTS0", "region_id"]):
        if cc not in newest:
            continue
        year, pop, flag = newest[cc]
        if year <= regional_years.get(cc, 0):
            continue
        same = [("NUTS0", cc)]
        for level in ("NUTS2", "NUTS3"):
            ids = catalog.loc[(catalog["level"] == level) & catalog["region_id"].str.startswith(cc), "region_id"]
            if len(ids) == 1:
                same.append((level, ids.iloc[0]))
        written = False
        for level, rid in same:
            if (BOUNDARY_VERSION, rid) in national_keys:
                continue
            rows.append({"region_id": rid, "level": level, "boundary_version": BOUNDARY_VERSION, "year": year,
                         "population": pop, "source_id": SOURCE_ID})
            written = True
        if written:
            flags[cc] = flag
    df = pd.DataFrame(rows, columns=POP_COLUMNS).sort_values(["level", "region_id"]).reset_index(drop=True)
    return df, flags


def national_population_keys(folder: Path = POPULATION_DIR) -> set[tuple[str, str]]:
    keys: set[tuple[str, str]] = set()
    for f in folder.glob("*.csv"):
        if f.name.startswith(FALLBACK_PREFIX) or f.name == OUT.name:
            continue
        df = pd.read_csv(f, dtype=str)
        keys |= set(zip(df["boundary_version"], df["region_id"]))
    return keys


def main(argv: list[str]) -> int:
    stat = json.loads(RAW_FILE.read_text(encoding="utf-8")) if "--offline" in argv else download()
    newest = parse(stat)
    catalog = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    catalog = catalog[catalog["boundary_version"] == BOUNDARY_VERSION]
    reg = pd.read_csv(REGIONAL, dtype=str)
    reg = reg[reg["level"] == "NUTS0"]
    out, flags = build(newest, dict(zip(reg["region_id"], reg["year"].astype(int))), catalog,
                       national_population_keys())
    if "--offline" not in argv:
        raw = RAW_FILE.read_bytes()
        flag_text = ", ".join(f"{cc} {f or 'none'}" for cc, f in flags.items()) or "none"
        (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
            dataset=DATASET, url=URL, downloaded=dt.date.today().isoformat(), updated=stat.get("updated", "?")[:10],
            latest=max(stat["dimension"]["time"]["category"]["index"]), flags=flag_text, file=RAW_FILE.name,
            size=len(raw), sha=hashlib.sha256(raw).hexdigest()), encoding="utf-8")
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions {out['region_id'].tolist()}; flags {flags}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
