"""Download Statistics Canada 2021 boundaries (census divisions + provinces/territories) as-is.

The usual StatCan download portal (www12.statcan.gc.ca .../boundary-limites/files-fichiers/*.zip)
sits behind a Cloudflare challenge that blocks automated downloads (QUESTIONS.md, Q6). The same
2021 boundary files are served by StatCan's own ArcGIS REST service (geo.statcan.gc.ca), which
this script queries as GeoJSON in WGS84.

It uses the *cartographic* boundary files (clipped to the shoreline, so coastal water and the
Great Lakes are not part of any region) with a light server-side generalisation (~50 m), so the
map shows detailed coasts and borders (Phase 0b, R3). Further generalisation happens per zoom
level, preserving shared borders (pipeline/simplify.py, tippecanoe --detect-shared-borders).

Usage:  .venv\\Scripts\\python.exe pipeline/download_boundaries_canada.py

Writes:
  data/raw/canada/statcan_cbf2021/lcd_000b21s_e.geojson   census divisions (293)
  data/raw/canada/statcan_cbf2021/lpr_000b21s_e.geojson   provinces and territories (13)
  data/raw/canada/statcan_cbf2021/SOURCE.md
(the GeoJSON files are ~20 MB and not versioned; regenerate them with this script)
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "canada" / "statcan_cbf2021"
SERVICE = "https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Cartographic_boundary_files/MapServer"
# layer id -> (output file, expected feature count)
LAYERS = {
    4: ("lcd_000b21s_e.geojson", 293),
    0: ("lpr_000b21s_e.geojson", 13),
}
# Server-side generalisation in degrees (~50 m, finer than GISCO 1:1M). The ungeneralised
# files are hundreds of MB (Arctic coastline); the map simplifies further per zoom level.
MAX_OFFSET_DEG = 0.0005
PAGE_SIZE = 10

SOURCE_MD = """# Statistics Canada — 2021 Census Cartographic Boundary Files (census divisions, provinces/territories)

- **Service**: {service} (ArcGIS REST, StatCan Statistical Geomatics Centre)
  - census divisions: layer 4 `lcd_000b21s_e` -> `lcd_000b21s_e.geojson`
  - provinces and territories: layer 0 `lpr_000b21s_e` -> `lpr_000b21s_e.geojson`
- **Query**: `where=1=1`, `outFields=*`, `outSR=4326`, `maxAllowableOffset={offset}` (server-side
  generalisation of ~50 m), `f=geojson`, paged by `resultOffset`.
- **Downloaded**: {today}
- **Licence**: Statistics Canada Open Licence
  (https://www.statcan.gc.ca/en/reference/licence).
- **Reference year**: 2021 Census geography (`CD2021`, `PR2021`).
- **Why not the zip**: the canonical download page
  (https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm)
  is behind a Cloudflare challenge that rejects automated clients; the REST service publishes the
  same Cartographic Boundary File layers.
- **Note**: these are the *cartographic* boundary files (clipped to the shoreline: coastal water
  and the Great Lakes are not part of any region), not the *digital* ones (which extend into water).
- **Region codes**: `CDUID` (4 digits, province+division) for census divisions, `PRUID`
  (2 digits) for provinces/territories. `DGUID` is also kept.
- **Canada as one unit**: StatCan publishes no country boundary file (the service has no country layer);
  `data/boundaries/CA2021_country.geojson` is the dissolve (geometric union) of the cleaned province/territory
  polygons, made by `pipeline/transform_boundaries_canada.py`. Geometry only; its figures are the ones StatCan
  publishes for Canada.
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
