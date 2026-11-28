r"""Download Cyprus's end-of-year de jure population by district (CYSTAT-DB) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. The
Cyprus districts (CYDIST2021, the geometry of the census 2021 modes, QUESTIONS.md Q36) had no population: Eurostat
only gives the whole country (CY = CY00 = CY000).

Table 1820055E "End of the Year De Jure Population by District (Urban/Rural Areas), Annual" (CYSTAT-DB PxWeb,
folder Population / Population; no key), urban/rural = Total, measure = "Number (000's)", newest year. CYSTAT
publishes it in thousands with one decimal: the figure is written as published x 1000 (so it is rounded to the
hundred, which the tooltip text says); nothing is estimated.

Geography: the 5 districts of the area controlled by the Government of the Republic (Lefkosia, Ammochostos,
Larnaka, Lemesos, Pafos) -> CYDIST2021 CY_D1, CY_D3, CY_D4, CY_D5, CY_D6, matched by name (the same units as the
census tables; CYSTAT's Ammochostos is its controlled part, as in the census). The unit "Areas without 2021 census
figures" (CY_DX) gets no population. The districts add up to the published Total within ROUND_TOLERANCE thousand
(CYSTAT's note: "figures may not add up to the total due to rounding"; checked). The Total row is not written:
the country already shows Eurostat demo_gind at 1 January of a later year.

Licence: CYSTAT-DB states none (QUESTIONS.md Q36): the raw extract is NOT versioned; the figures are shown citing
CYSTAT.

Writes:
  data/raw/cyprus/cystat_population/1820055E_<year>.json (not versioned) + SOURCE.md
  data/processed/population/cyprus_cystat_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_cystat_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "cyprus/cystat_population"
TABLE = "1820055E.px"
FOLDER_URL = "https://cystatdb.cystat.gov.cy/api/v1/en/8.CYSTAT-DB/Population/Population/"
TABLE_URL = FOLDER_URL + TABLE
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "cyprus" / "cystat_population"
OUT = schema.PROCESSED_DIR / "population" / "cyprus_cystat_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
AREA_DIM, DISTRICT_DIM, YEAR_DIM, MEASURE_DIM = "URBAN/RURAL AREAS", "DISTRICT", "YEAR", "NUMBER, PERCENTAGE"
MEASURE_TEXT = "Number (000's)"
VERSION, LEVEL = "CYDIST2021", "district"
NO_FIGURES = "CY_DX"          # "Areas without 2021 census figures": never gets a population
ROUND_TOLERANCE = 0.3         # thousand persons: 5 districts rounded to 0.1 thousand each

SOURCE_MD = """# CYSTAT — end-of-year de jure population by district, 31 December {year}

- **Publisher**: Statistical Service of Cyprus (CYSTAT).
- **API**: CYSTAT-DB PxWeb, {url} (table 1820055E "End of the Year De Jure Population by District (Urban/Rural
  Areas), Annual", English edition, no key).
- **Reference date**: end of {year} (31 December). Table last updated {updated}.
- **Download date**: {date}
- **Licence**: not stated by CYSTAT-DB (QUESTIONS.md Q36): the raw extract is not versioned, regenerate it with
  `pipeline/download_cystat_population.py`. Source cited as: Statistical Service of Cyprus (CYSTAT), demographic
  statistics.
- **Query**: urban/rural = Total, every district and the Total, year = {year}, measure = "Number (000's)".
  JSON-stat 2.
- **Variable**: total de jure population, published in thousands with one decimal; written as published x 1000
  (rounded to the hundred). Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the 5 districts of the government-controlled area -> CYDIST2021 (by name; the census 2021
  units). "Areas without 2021 census figures" gets no population. Districts add up to the published Total
  ({total} thousand) within {tol} thousand (rounding, as CYSTAT notes; checked). CYSTAT notes: {notes}
- **File**: `{file}` ({size} bytes, SHA-256 {sha}).
- **Reproduce**: `pipeline/download_cystat_population.py` → `data/processed/population/cyprus_cystat_population.csv`.
"""


def catalog() -> dict[str, str]:
    """{district name: CY_D<n>} of CYDIST2021, without the unit that has no figures."""
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str)
    return {name: rid for rid, name in zip(cat["region_id"], cat["name"]) if rid != NO_FIGURES}


def _code(var: dict, text: str) -> str:
    return next(c for c, t in zip(var["values"], var["valueTexts"]) if t == text)


def download() -> Path:
    meta = requests.get(TABLE_URL, headers=HEADERS, timeout=60)
    meta.raise_for_status()
    variables = {v["code"]: v for v in meta.json()["variables"]}
    years = variables[YEAR_DIM]
    y_code, year = max(zip(years["values"], years["valueTexts"]), key=lambda t: int(t[1]))
    q = {"query": [{"code": AREA_DIM, "selection": {"filter": "item", "values": [_code(variables[AREA_DIM], "Total")]}},
                   {"code": YEAR_DIM, "selection": {"filter": "item", "values": [y_code]}},
                   {"code": MEASURE_DIM, "selection": {"filter": "item",
                                                       "values": [_code(variables[MEASURE_DIM], MEASURE_TEXT)]}}],
         "response": {"format": "json-stat2"}}
    r = requests.post(TABLE_URL, json=q, headers=HEADERS, timeout=120)
    r.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"1820055E_{year}.json"
    path.write_bytes(r.content)
    ds = r.json()
    folder = requests.get(FOLDER_URL, headers=HEADERS, timeout=60)
    folder.raise_for_status()
    updated = next((t.get("updated", "?") for t in folder.json() if t.get("id") == TABLE), "?")
    labels = ds["dimension"][DISTRICT_DIM]["category"]["label"]
    total = ds["value"][ds["dimension"][DISTRICT_DIM]["category"]["index"][
        next(c for c, t in labels.items() if t == "Total")]]
    notes = " ".join(" ".join(re.sub(r"<A HREF[^>]*>[^<]*</A>", "", n).split()) for n in ds.get("note", []))
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, url=TABLE_URL, updated=updated, date=dt.date.today().isoformat(), total=total,
        tol=ROUND_TOLERANCE, notes=notes, file=path.name, size=len(r.content),
        sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    return path


def parse(ds: dict, units: dict[str, str]) -> pd.DataFrame:
    for dim, n in zip(ds["id"], ds["size"]):
        if dim != DISTRICT_DIM and n != 1:
            raise SystemExit(f"{dim}: {n} values, expected 1")
    if next(iter(ds["dimension"][MEASURE_DIM]["category"]["label"].values())) != MEASURE_TEXT:
        raise SystemExit("the extract is not the number of persons in thousands")
    if next(iter(ds["dimension"][AREA_DIM]["category"]["label"].values())) != "Total":
        raise SystemExit("the extract is not urban + rural")
    year = int(next(iter(ds["dimension"][YEAR_DIM]["category"]["label"].values())))
    cat = ds["dimension"][DISTRICT_DIM]["category"]
    total, rows = None, []
    for code, pos in cat["index"].items():
        label, v = cat["label"][code].strip(), ds["value"][pos]
        if not isinstance(v, (int, float)) or v < 0:
            raise SystemExit(f"{label}: unexpected value {v!r}")
        if label == "Total":
            total = v
            continue
        if label not in units:
            raise SystemExit(f"district {label!r} not in {VERSION}")
        rows.append({"region_id": units[label], "level": LEVEL, "boundary_version": VERSION,
                     "population": int(round(v * 1000)), "thousands": v})
    if {r["region_id"] for r in rows} != set(units.values()):
        raise SystemExit(f"districts missing: {sorted(set(units.values()) - {r['region_id'] for r in rows})}")
    if total is None:
        raise SystemExit("no Total row")
    if abs(sum(r["thousands"] for r in rows) - total) > ROUND_TOLERANCE:
        raise SystemExit(f"districts add up to {sum(r['thousands'] for r in rows):.1f}, Total {total}")
    df = pd.DataFrame(rows).sort_values("region_id")
    df["year"] = year
    df["source_id"] = SOURCE_ID
    return df[POP_COLUMNS].reset_index(drop=True)


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        files = sorted(RAW.glob("1820055E_*.json"))
        if not files:
            print(f"Missing extract in {RAW}; run without --offline")
            return 1
        path = files[-1]
    else:
        path = download()
    df = parse(json.loads(path.read_bytes().decode("utf-8-sig")), catalog())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} districts, end of {df['year'].iloc[0]}, "
          f"sum {df['population'].sum()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
