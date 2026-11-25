"""Jersey outline (Natural Earth admin-0, 1:10m) -> geometry and region catalog.

Usage:  .venv/Scripts/python.exe pipeline/transform_boundaries_jersey_country.py

Reads   data/raw/world/natural_earth_admin0/ne_10m_admin_0_countries.zip   (public domain; pipeline/download_natural_earth.py)
Writes  data/boundaries/JENE511.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/JENE511.regions.csv   (catalog for validate.py)

Jersey is one unit with the Island-wide tables of the 2021 census (QUESTIONS.md Q44 = C, which names the Natural Earth
polygon: geoBoundaries has no Jersey and the official parish boundaries of opendata.gov.je refuse scripted
connections). region_id = ISO 3166-1 alpha-2 "JE"; level = country (drawn with the first-level regions of the
countries outside NUTS); boundary_version JENE511 (Natural Earth 5.1.1). name = "Jersey" (also the English name).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import mapping

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "world" / "natural_earth_admin0" / "ne_10m_admin_0_countries.zip"
BOUNDARY_VERSION = "JENE511"
LEVEL = "country"
REGION_ID = "JE"
NAME = "Jersey"
GRID = 1e-5


def main() -> int:
    if not RAW.is_file():
        print(f"Missing {RAW}; run pipeline/download_natural_earth.py first")
        return 1
    g = gpd.read_file(RAW)
    g = g[g["ADM0_A3"] == "JEY"]
    if len(g) != 1:
        raise ValueError(f"expected one JEY feature, got {len(g)}")
    geom = shapely.set_precision(g.geometry.values, GRID)[0]
    if not geom.is_valid or geom.is_empty:
        raise ValueError("invalid Jersey outline after snapping")
    props = {"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
             "name": NAME, "name_en": "", "country": "JE"}
    geo_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection",
                                    "features": [{"type": "Feature", "geometry": mapping(geom), "properties": props}]},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({geo_path.stat().st_size / 1e3:.1f} kB)")
    cat_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerow([BOUNDARY_VERSION, LEVEL, REGION_ID, NAME, "", "JE"])
    print(f"Saved: {cat_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
