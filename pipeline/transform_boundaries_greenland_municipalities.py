"""Greenland municipalities (geoBoundaries GRL ADM1) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_greenland_municipalities.py

Reads   data/raw/greenland/geoboundaries_adm1/geoBoundaries-GRL-ADM1.geojson   (6 units, Wikipedia via geoBoundaries)
Writes  data/boundaries/GLMUN2018.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/GLMUN2018.regions.csv   (catalog for validate.py)
        data/boundaries/GLADM2026.geojson + .regions.csv   (country level, see below)

region_id = ISO 3166-2 code (geoBoundaries `shapeISO`: GL-KU, GL-SM, ...; GL-UO = the National Park, outside the
municipalities); level = kommune (the only level, drawn with the first-level regions of the countries outside NUTS); boundary_version GLMUN2018 (the five municipalities in force since
1 January 2018, when Qaasuitsup was split into Avannaata and Qeqertalik: the units of the Statistics Greenland
tables). name = the unit's label in the Statistics Greenland tables (BEXST8G: "Kommune Kujalleq", ...,
"Outside municipalities"); name_en = the geoBoundaries `shapeName` (English, as published there), shown on the map.
Statistics Greenland's "Outside municipalities" also includes Pituffik, an enclave inside Avannaata that is not a
separate polygon here; its few residents are drawn on the National Park (QUESTIONS.md Q37).

Country level (GLADM2026, level NUTS0; as Moldova's MDADM2024 and Armenia's AMADM2024): the whole of Greenland as one
unit "GL" = the union of the six units, for the "Total" line that Statistics Greenland publishes in the same tables
(drawn at the Countries level). name = the official Greenlandic name, name_en = "Greenland".

Coordinates are snapped to a 5-decimal grid with shapely.set_precision; the result must be a valid coverage
(no gaps or overlaps; checked) for the shared-border simplification of build_dev_geojson.py.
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

RAW_GEO = schema.RAW_DIR / "greenland" / "geoboundaries_adm1" / "geoBoundaries-GRL-ADM1.geojson"
BOUNDARY_VERSION = "GLMUN2018"
LEVEL = "kommune"
GRID = 1e-5
COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID = "GLADM2026", "NUTS0", "GL"
COUNTRY_NAME, COUNTRY_NAME_EN = "Kalaallit Nunaat", "Greenland"
# ISO 3166-2 -> label of the unit in the Statistics Greenland tables (BEXST8G, district dimension).
STATGL_NAMES = {
    "GL-KU": "Kommune Kujalleq",
    "GL-SM": "Kommuneqarfik Sermersooq",
    "GL-QE": "Qeqqata Kommunia",
    "GL-QT": "Kommune Qeqertalik",
    "GL-AV": "Avannaata Kommunia",
    "GL-UO": "Outside municipalities",
}


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_greenland_municipalities.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    if sorted(g["shapeISO"]) != sorted(STATGL_NAMES):
        raise ValueError(f"unexpected units: {sorted(g['shapeISO'])}")
    g["geometry"] = shapely.set_precision(g.geometry.values, GRID)
    if not shapely.coverage_is_valid(g.geometry.values):
        raise ValueError("the first-level units are not a valid coverage after snapping")

    features, catalog = [], []
    for row in g.sort_values("shapeISO").itertuples():
        rid, name = row.shapeISO, STATGL_NAMES[row.shapeISO]
        name_en = row.shapeName.strip()
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "GL"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, "GL"))

    geo_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({len(features)} features, {geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows(catalog)
    print(f"Saved: {cat_path}")
    write_country(g)
    return 0


def write_country(g) -> None:
    """GLADM2026: the whole country as one unit "GL" (union of the five municipalities and the area outside them, snapped to the same grid)."""
    geom = shapely.set_precision(shapely.union_all(g.geometry.values), GRID)
    feature = {"type": "Feature", "geometry": mapping(geom),
               "properties": {"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION,
                              "name": COUNTRY_NAME, "name_en": COUNTRY_NAME_EN, "country": COUNTRY_ID}}
    geo_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} (1 feature, {geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerow((COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID, COUNTRY_NAME, COUNTRY_NAME_EN, COUNTRY_ID))
    print(f"Saved: {cat_path}")


if __name__ == "__main__":
    sys.exit(main())
