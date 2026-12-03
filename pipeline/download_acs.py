"""Download ACS 5-year or 1-year tables (Census Bureau Table-Based Summary File) as published.

The api.census.gov API requires a key (it redirects to missing_key.html), so the bulk
Summary File downloads are used instead; they need no key. Each table carries ALL
U.S. geographies (states, counties, ...) in a single .dat file.

Usage:  .venv\\Scripts\\python.exe pipeline/download_acs.py B03002 [B04006 ...]

Writes to data/raw/eeuu/acs5_<year>/:
  acsdt5y<year>-<table>.dat     data ('|' delimited)
  Geos<year>5YR.txt             geography catalog (GEO_ID <-> name/level)
  ACS<year>5YR_Table_Shells.txt official labels of every variable
  SOURCE.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS = {5: 2024, 1: 2025}   # product (5-year / 1-year) -> newest release year


def paths(product: int) -> tuple[int, str, Path, list[str]]:
    year = PRODUCTS[product]
    base = f"https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF"
    out = ROOT / "data" / "raw" / "eeuu" / f"acs{product}_{year}"
    common = [f"documentation/Geos{year}{product}YR.txt", f"documentation/ACS{year}{product}YR_Table_Shells.txt"]
    return year, base, out, common


SOURCE_MD = {
    5: """# U.S. Census Bureau — American Community Survey 5-Year Estimates {year} (2020-2024), Table-Based Summary File

- **Base URL**: {base}/ (`data/5YRData/` and `documentation/`)
- **Tables downloaded**: {tablas}
- **Download date**: {fecha}
- **Licence**: public domain (U.S. Government Work).
- **Reference year**: {year} (period 2020-2024, 5-year estimates).
- **Why not the API**: `api.census.gov` recently started requiring a key; these files do not.
- **Levels**: county (priority), state and nation (`0100000US`), all inside each `.dat`; they are separated using `Geos{year}5YR.txt`.
- **Files**: `acsdt5y{year}-<table>.dat` (data), `Geos{year}5YR.txt` (geographies),
  `ACS{year}5YR_Table_Shells.txt` (official variable labels).
- **Use**: counties without a newer 1-year estimate (see `data/raw/eeuu/acs1_2025/`).
""",
    1: """# U.S. Census Bureau — American Community Survey 1-Year Estimates {year}, Table-Based Summary File

- **Base URL**: {base}/ (`data/1YRData/` and `documentation/`)
- **Tables downloaded**: {tablas}
- **Download date**: {fecha}
- **Licence**: public domain (U.S. Government Work).
- **Reference year**: {year} (calendar year {year}, 1-year estimates; released September {next}).
- **Coverage**: only geographies with 65,000 people or more (the nation, every state, the larger counties; the United States record, GEO_ID `0100000US`, is the
  50 states and DC, without Puerto Rico). Smaller counties keep
  the 5-year estimates 2020-2024 (`data/raw/eeuu/acs5_2024/`): the newest official figure of each region wins
  (QUESTIONS.md Q58), with its year and kind shown in the map.
- **Files**: `acsdt1y{year}-<table>.dat` (data), `Geos{year}1YR.txt` (geographies),
  `ACS{year}1YR_Table_Shells.txt` (official variable labels).
""",
}


def fetch(base: str, rel: str, dest: Path) -> None:
    print(f"Downloading {rel} ...")
    with requests.get(f"{base}/{rel}", stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(dest, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    print(f"  -> {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)")


def main(args: list[str]) -> int:
    product = 1 if "--one-year" in args else 5
    tables = [a for a in args if not a.startswith("--")]
    if not tables:
        print(__doc__)
        return 2
    year, base, out_dir, common = paths(product)
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel in common:
        fetch(base, rel, out_dir / Path(rel).name)
    for t in tables:
        name = f"acsdt{product}y{year}-{t.lower()}.dat"
        fetch(base, f"data/{product}YRData/{name}", out_dir / name)
    present = sorted(p.stem.split("-")[1].upper() for p in out_dir.glob(f"acsdt{product}y*.dat"))
    (out_dir / "SOURCE.md").write_text(
        SOURCE_MD[product].format(year=year, next=year + 1, base=base, tablas=", ".join(present),
                                  fecha=date.today().isoformat()),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
