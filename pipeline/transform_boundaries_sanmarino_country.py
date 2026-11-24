"""San Marino outline (geoBoundaries SMR ADM0) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_sanmarino_country.py

Reads   data/raw/san_marino/geoboundaries_adm0/geoBoundaries-SMR-ADM0.geojson   (OpenStreetMap via geoBoundaries,
        ODbL 1.0)
Writes  data/boundaries/SMADM2017.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/SMADM2017.regions.csv   (catalog for validate.py)

San Marino is one unit (QUESTIONS.md Q40 = A: its figures exist only for the whole country). region_id = ISO 3166-1
alpha-2 "SM"; level = country (drawn with the first-level regions of the countries outside NUTS, under every Detail
option); boundary_version SMADM2017 (geoBoundaries says "year represented 2017"). name = "San Marino" (official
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

RAW_GEO = schema.RAW_DIR / "san_marino" / "geoboundaries_adm0" / "geoBoundaries-SMR-ADM0.geojson"
BOUNDARY_VERSION = "SMADM2017"
LEVEL = "country"
REGION_ID = "SM"
NAME = "San Marino"
GRID = 1e-5


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_sanmarino_country.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    if len(g) != 1 or g.iloc[0]["shapeGroup"] != "SMR":
        raise ValueError(f"expected one SMR feature, got {list(g.get('shapeGroup', []))}")
    geom = shapely.set_precision(g.geometry.values, GRID)[0]
    if not geom.is_valid or geom.is_empty:
        raise ValueError("invalid San Marino outline after snapping")

    props = {"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
             "name": NAME, "name_en": "", "country": "SM"}
    geo_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection",
                                    "features": [{"type": "Feature", "geometry": mapping(geom), "properties": props}]},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({geo_path.stat().st_size / 1e3:.1f} kB)")
    cat_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerow([BOUNDARY_VERSION, LEVEL, REGION_ID, NAME, "", "SM"])
    print(f"Saved: {cat_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
