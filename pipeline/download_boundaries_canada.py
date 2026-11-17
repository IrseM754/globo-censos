"""Download Statistics Canada 2021 boundaries (census divisions + provinces/territories) as-is.

The usual StatCan download portal (www12.statcan.gc.ca .../boundary-limites/files-fichiers/*.zip)
sits behind a Cloudflare challenge that blocks automated downloads (QUESTIONS.md, Q6). The same
2021 Digital Boundary Files are served by StatCan's own ArcGIS REST service
(geo.statcan.gc.ca), which this script queries as GeoJSON in WGS84.

Usage:  .venv\\Scripts\\python.exe pipeline/download_boundaries_canada.py

Writes:
  data/raw/canada/statcan_dbf2021/lcd_000a21s_e.geojson   census divisions (293)
  data/raw/canada/statcan_dbf2021/lpr_000a21s_e.geojson   provinces and territories (13)
  data/raw/canada/statcan_dbf2021/SOURCE.md
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "canada" / "statcan_dbf2021"
SERVICE = "https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Digital_boundary_files/MapServer"
# layer id -> (output file, expected feature count)
LAYERS = {
    4: ("lcd_000a21s_e.geojson", 293),
    0: ("lpr_000a21s_e.geojson", 13),
}
# Server-side generalisation in degrees (~1 km). The raw DBF is very detailed (hundreds of MB
# for the whole country); a web globe does not need sub-kilometre detail.
MAX_OFFSET_DEG = 0.01
PAGE_SIZE = 50

SOURCE_MD = """# Statistics Canada — 2021 Census Digital Boundary Files (census divisions, provinces/territories)

- **Service**: {service} (ArcGIS REST, StatCan Statistical Geomatics Centre)
  - census divisions: layer 4 `lcd_000a21s_e` -> `lcd_000a21s_e.geojson`
  - provinces and territories: layer 0 `lpr_000a21s_e` -> `lpr_000a21s_e.geojson`
- **Query**: `where=1=1`, `outFields=*`, `outSR=4326`, `maxAllowableOffset={offset}` (server-side
  generalisation of ~1 km), `f=geojson`, paged by `resultOffset`.
- **Downloaded**: {today}
- **Licence**: Statistics Canada Open Licence
  (https://www.statcan.gc.ca/en/reference/licence).
- **Reference year**: 2021 Census geography (`CD2021`, `PR2021`).
- **Why not the zip**: the canonical download page
  (https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm)
  is behind a Cloudflare challenge that rejects automated clients; the REST service publishes the
  same Digital Boundary File layers.
- **Note**: these are *digital* boundary files (they include coastal water), not the *cartographic*
  ones; fine for a world-scale globe.
- **Region codes**: `CDUID` (4 digits, province+division) for census divisions, `PRUID`
  (2 digits) for provinces/territories. `DGUID` is also kept.
"""


def fetch_layer(layer: int) -> dict:
    features: list = []
    offset = 0
    while True:
        params = {
            "where": "1=1", "outFields": "*", "outSR": 4326, "f": "geojson",
            "maxAllowableOffset": MAX_OFFSET_DEG, "orderByFields": "OBJECTID",
            "resultOffset": offset, "resultRecordCount": PAGE_SIZE,
        }
        resp = requests.get(f"{SERVICE}/{layer}/query", params=params, timeout=300)
        resp.raise_for_status()
        page = resp.json()
        if "error" in page:
            raise RuntimeError(f"ArcGIS error on layer {layer}: {page['error']}")
        batch = page.get("features", [])
        features.extend(batch)
        print(f"  layer {layer}: {len(features)} features")
        if len(batch) < PAGE_SIZE:
            break
        offset += PAGE_SIZE
    return {"type": "FeatureCollection", "features": features}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for layer, (filename, expected) in LAYERS.items():
        print(f"Downloading layer {layer} ...")
        fc = fetch_layer(layer)
        if len(fc["features"]) != expected:
            raise RuntimeError(f"layer {layer}: got {len(fc['features'])} features, expected {expected}")
        path = OUT_DIR / filename
        path.write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
        print(f"Saved: {path} ({path.stat().st_size / 1_000_000:.1f} MB)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(service=SERVICE, offset=MAX_OFFSET_DEG, today=date.today().isoformat()),
        encoding="utf-8",
    )
    print(f"Saved: {OUT_DIR / 'SOURCE.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
