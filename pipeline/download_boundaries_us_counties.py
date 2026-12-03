"""Download the U.S. cartographic boundaries (Census Bureau) as published: counties and states.

Usage:  .venv\\Scripts\\python.exe pipeline/download_boundaries_us_counties.py

Writes:
  data/raw/eeuu/census_cb/cb_2024_us_county_500k.zip
  data/raw/eeuu/census_cb/cb_2024_us_state_500k.zip
  data/raw/eeuu/census_cb/SOURCE.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "eeuu" / "census_cb"
FILES = {
    "cb_2024_us_county_500k.zip": "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip",
    "cb_2024_us_state_500k.zip": "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_500k.zip",
}

SOURCE_MD = """# U.S. Census Bureau — Cartographic Boundary Files (counties and states)

- **URLs**:
  - counties: {url_county}
  - states: {url_state}
- **Download date**: {fecha}
- **Licence**: public domain (U.S. Government Work).
- **Reference year**: 2024 (`CB2024`).
- **Resolution**: 1:500,000 (`500k`), generalised for web maps (do not use for fine geodetic analysis).
- **Content**:
  - counties (`cb_2024_us_county_500k`): one polygon per county or equivalent (Louisiana parishes, \
Alaska boroughs/census areas, independent cities...). `GEOID` (5-digit FIPS, state+county) is the \
official region code — priority level (Q3).
  - states (`cb_2024_us_state_500k`): one polygon per state + DC + territories. `GEOID` (2-digit \
FIPS) is the official region code — additional selectable level (Q3).
  - nation (derived, `pipeline/transform_boundaries_us.py`): the union of the 50 states and DC of the state file, region_id `US` (GEOID of the Census nation files) — territory of the Census "United States" record (summary level 010, GEO_ID `0100000US`) of the ACS and decennial census, without Puerto Rico and the Island Areas. The Census nation file (`cb_2024_us_nation_5m`/`_20m`) has no 500k version and includes Puerto Rico and the Island Areas, so it is not used. Only geometry is merged.
- **Format**: shapefile (.shp/.dbf/.shx/.prj) inside each zip.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for filename, url in FILES.items():
        out_path = OUT_DIR / filename
        print(f"Downloading {url} ...")
        resp = requests.get(url, timeout=120)
        resp.raise_for_status()
        out_path.write_bytes(resp.content)
        print(f"Saved: {out_path} ({len(resp.content) / 1_000_000:.1f} MB)")

    source_path = OUT_DIR / "SOURCE.md"
    source_path.write_text(
        SOURCE_MD.format(
            url_county=FILES["cb_2024_us_county_500k.zip"],
            url_state=FILES["cb_2024_us_state_500k.zip"],
            fecha=date.today().isoformat(),
        ),
        encoding="utf-8",
    )
    print(f"Saved: {source_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
