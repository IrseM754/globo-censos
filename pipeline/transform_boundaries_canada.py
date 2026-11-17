"""Canadian boundaries (raw StatCan GeoJSON) -> geometry + region catalogue (data/boundaries/).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_canada.py

Reads (from pipeline/download_boundaries_canada.py):
  data/raw/canada/statcan_dbf2021/lcd_000a21s_e.geojson
  data/raw/canada/statcan_dbf2021/lpr_000a21s_e.geojson
Writes (one file per level, same boundary_version so levels can be switched — Q3):
  data/boundaries/CA2021_census_division.geojson / .regions.csv   (priority level)
  data/boundaries/CA2021_province.geojson        / .regions.csv

Region catalogue columns: boundary_version, level, region_id, name, name_en
  name     official name as published by StatCan (bilingual "English / French" for provinces)
  name_en  English name when StatCan publishes one separately (PRENAME); empty otherwise
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import geopandas as gpd
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw" / "canada" / "statcan_dbf2021"
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
BOUNDARY_VERSION = "CA2021"
# level -> (raw file, id field, official-name field, English-name field or None)
LEVELS = {
    "census_division": ("lcd_000a21s_e.geojson", "CDUID", "CDNAME", None),
    "province": ("lpr_000a21s_e.geojson", "PRUID", "PRNAME", "PRENAME"),
}


def transform_one(level: str, raw_name: str, id_field: str, name_field: str,
                  name_en_field: str | None) -> None:
    raw_path = RAW_DIR / raw_name
    if not raw_path.is_file():
        print(f"Missing {raw_path}; run pipeline/download_boundaries_canada.py first")
        return
    gdf = gpd.read_file(raw_path).to_crs(4326)
    # Server-side generalisation can produce a few self-intersections; repair them.
    gdf["geometry"] = gdf.geometry.apply(lambda g: g if g.is_valid else make_valid(g))

    features, rows = [], []
    for _, row in gdf.sort_values(id_field).iterrows():
        region_id = str(row[id_field])
        name = row[name_field]
        name_en = row[name_en_field] if name_en_field else ""
        features.append({
            "type": "Feature",
            "geometry": row.geometry.__geo_interface__,
            "properties": {
                "region_id": region_id, "level": level,
                "boundary_version": BOUNDARY_VERSION,
                "name": name, "name_en": name_en or None,
                "dguid": row.get("DGUID"), "pruid": row.get("PRUID"),
            },
        })
        rows.append((BOUNDARY_VERSION, level, region_id, name, name_en or ""))

    geo_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {geo_path} ({len(features)} features)")

    csv_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.regions.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en"])
        w.writerows(rows)
    print(f"Saved: {csv_path} ({len(rows)} rows)")


def main() -> int:
    BOUNDARIES_DIR.mkdir(parents=True, exist_ok=True)
    for level, args in LEVELS.items():
        transform_one(level, *args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
