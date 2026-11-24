"""Gibraltar outline (geoBoundaries GIB ADM0) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_gibraltar_country.py

Reads   data/raw/gibraltar/geoboundaries_adm0/geoBoundaries-GIB-ADM0.geojson   (Sentinel-2 land cover via
        geoBoundaries, CC BY 4.0)
Writes  data/boundaries/GIADM2021.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/GIADM2021.regions.csv   (catalog for validate.py)

Gibraltar is one unit (QUESTIONS.md Q43 = A: its figures exist only for the whole territory). region_id = ISO 3166-1
alpha-2 "GI"; level = country (drawn with the first-level regions of the countries outside NUTS, under every Detail
option); boundary_version GIADM2021 (geoBoundaries says "year represented 2021"). name = "Gibraltar" (official
short name, also the English one: name_en empty).

Coordinates are snapped to a 5-decimal grid with shapely.set_precision (as the other ADM1 layers).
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

RAW_GEO = schema.RAW_DIR / "gibraltar" / "geoboundaries_adm0" / "geoBoundaries-GIB-ADM0.geojson"
BOUNDARY_VERSION = "GIADM2021"
LEVEL = "country"
REGION_ID = "GI"
NAME = "Gibraltar"
GRID = 1e-5


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_gibraltar_country.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    if len(g) != 1 or g.iloc[0]["shapeGroup"] != "GIB":
        raise ValueError(f"expected one GIB feature, got {list(g.get('shapeGroup', []))}")
    geom = shapely.set_precision(g.geometry.values, GRID)[0]
    if not geom.is_valid or geom.is_empty:
        raise ValueError("invalid Gibraltar outline after snapping")

    props = {"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
             "name": NAME, "name_en": "", "country": "GI"}
    geo_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection",
                                    "features": [{"type": "Feature", "geometry": mapping(geom), "properties": props}]},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({geo_path.stat().st_size / 1e3:.1f} kB)")
    cat_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerow([BOUNDARY_VERSION, LEVEL, REGION_ID, NAME, "", "GI"])
    print(f"Saved: {cat_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
