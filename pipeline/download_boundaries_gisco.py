r"""Download the GISCO (Eurostat) NUTS boundaries as published, untransformed.

Usage:  .venv\Scripts\python.exe pipeline/download_boundaries_gisco.py [2024|2021]

  2024 (default) -> data/raw/europa/gisco/NUTS_RG_01M_2024_4326.geojson         (1:1M, not versioned)
  2021           -> data/raw/europa/gisco_nuts2021/NUTS_RG_01M_2021_4326.geojson (1:1M, ~72 MB,
                    not versioned; the classification of the Eurostat Census 2021 hub tables)

Both use the 1:1M scale (the most detailed GISCO publishes): the map must show detailed borders,
and generalisation happens later, per zoom level and preserving shared borders (simplify.py,
tippecanoe --detect-shared-borders).

Each folder also gets its SOURCE.md.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/"

# year -> (folder, scale code, human scale, version note)
VERSIONS = {
    "2024": ("gisco", "01M", "1:1 million (`01M`), the most detailed scale GISCO publishes",
             "2024 (`NUTS2024`, in force in the EU since 1 January 2024)"),
    "2021": ("gisco_nuts2021", "01M", "1:1 million (`01M`), the most detailed scale GISCO publishes",
             "2021 (`NUTS2021`, in force in the EU from 1 January 2021 to 31 December 2023; the "
             "classification used by the Eurostat Census 2021 hub tables `cens_21*_r3`)"),
}

SOURCE_MD = """# GISCO — NUTS boundaries ({year})

- **URL**: {url}
- **Download date**: {fecha}
- **Licence**: Eurostat/GISCO — free reuse with acknowledgement of the source \
(https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics).
- **Reference year (NUTS version)**: {version}.
- **Resolution**: {scale}.
- **Content**: the four NUTS levels in a single file (`LEVL_CODE` 0, 1, 2, 3), all EU/EFTA/candidate \
countries published by GISCO. `NUTS_ID` is the official region code.
- **CRS**: EPSG:4326 (lon/lat).
- **Reproduce**: `pipeline/download_boundaries_gisco.py {year}` + `pipeline/transform_boundaries_gisco.py {year}`.
"""


def filename(year: str) -> str:
    return f"NUTS_RG_{VERSIONS[year][1]}_{year}_4326.geojson"


def raw_path(year: str) -> Path:
    return ROOT / "data" / "raw" / "europa" / VERSIONS[year][0] / filename(year)


def main(argv: list[str]) -> int:
    year = argv[0] if argv else "2024"
    if year not in VERSIONS:
        print(__doc__)
        return 2
    _, _, scale, version = VERSIONS[year]
    url = BASE_URL + filename(year)
    out_path = raw_path(year)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} ...")
    resp = requests.get(url, timeout=600)
    resp.raise_for_status()
    out_path.write_bytes(resp.content)
    print(f"Saved: {out_path} ({len(resp.content) / 1_000_000:.1f} MB)")

    source_path = out_path.parent / "SOURCE.md"
    source_path.write_text(
        SOURCE_MD.format(year=year, url=url, fecha=date.today().isoformat(), scale=scale, version=version),
        encoding="utf-8",
    )
    print(f"Saved: {source_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
