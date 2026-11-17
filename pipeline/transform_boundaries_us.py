"""U.S. boundaries (raw Census shapefiles) -> geometry + catalog (data/boundaries/).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_us.py

Reads:
  data/raw/eeuu/census_cb/cb_2024_us_county_500k.zip
  data/raw/eeuu/census_cb/cb_2024_us_state_500k.zip
Writes (one per level, same boundary_version so levels can be switched — Q3):
  data/boundaries/CB2024_county.geojson / .regions.csv
  data/boundaries/CB2024_state.geojson  / .regions.csv
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import geopandas as gpd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw" / "eeuu" / "census_cb"
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
BOUNDARY_VERSION = "CB2024"
LEVELS = {
    "county": ("cb_2024_us_county_500k.zip", "county"),
    "state": ("cb_2024_us_state_500k.zip", "state"),
}


def transform_one(zip_name: str, level: str) -> None:
    zip_path = RAW_DIR / zip_name
    if not zip_path.is_file():
        print(f"Missing {zip_path}; run pipeline/download_boundaries_us_counties.py first")
        return
    gdf = gpd.read_file(f"zip://{zip_path}").to_crs(4326)

    out_features = []
    catalog_rows = []
    for _, row in gdf.iterrows():
        region_id = str(row["GEOID"])
        out_features.append({
            "type": "Feature",
            "geometry": json.loads(gpd.GeoSeries([row.geometry]).to_json())["features"][0]["geometry"],
            "properties": {
                "region_id": region_id,
                "level": level,
                "boundary_version": BOUNDARY_VERSION,
                "name": row.get("NAME"),
                "name_en": "",  # the official name is already English
                "state_fp": row.get("STATEFP"),
            },
        })
        catalog_rows.append((BOUNDARY_VERSION, level, region_id, row.get("NAME"), ""))

    geo_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.geojson"
    geo_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": out_features}, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Saved: {geo_path} ({len(out_features)} features)")

    csv_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.regions.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en"])
        w.writerows(catalog_rows)
    print(f"Saved: {csv_path} ({len(catalog_rows)} rows)")


def main() -> int:
    BOUNDARIES_DIR.mkdir(parents=True, exist_ok=True)
    for level, (zip_name, _) in LEVELS.items():
        transform_one(zip_name, level)
    return 0


if __name__ == "__main__":
    sys.exit(main())
