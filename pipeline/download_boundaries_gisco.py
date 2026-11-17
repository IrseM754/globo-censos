"""Download the GISCO (Eurostat) NUTS boundaries as published, untransformed.

Usage:  .venv\\Scripts\\python.exe pipeline/download_boundaries_gisco.py

Writes:
  data/raw/europa/gisco/NUTS_RG_20M_2024_4326.geojson
  data/raw/europa/gisco/SOURCE.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "europa" / "gisco"
URL = "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_20M_2024_4326.geojson"
FILENAME = "NUTS_RG_20M_2024_4326.geojson"

SOURCE_MD = """# GISCO — NUTS boundaries

- **URL**: {url}
- **Download date**: {fecha}
- **Licence**: Eurostat/GISCO — free reuse with acknowledgement of the source \
(https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics).
- **Reference year (NUTS version)**: 2024 (`NUTS2024`, in force in the EU since 1 January 2024).
- **Resolution**: 1:20 million (`20M`), simplified geometries suitable for a full world map.
- **Content**: the four NUTS levels in a single file (`LEVL_CODE` 0, 1, 2, 3), all EU/EFTA/candidate \
countries published by GISCO. `NUTS_ID` is the official region code.
- **CRS**: EPSG:4326 (lon/lat).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / FILENAME
    print(f"Downloading {URL} ...")
    resp = requests.get(URL, timeout=120)
    resp.raise_for_status()
    out_path.write_bytes(resp.content)
    print(f"Saved: {out_path} ({len(resp.content) / 1_000_000:.1f} MB)")

    source_path = OUT_DIR / "SOURCE.md"
    source_path.write_text(
        SOURCE_MD.format(url=URL, fecha=date.today().isoformat()),
        encoding="utf-8",
    )
    print(f"Saved: {source_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
