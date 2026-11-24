"""Andorra parishes (geoBoundaries AND ADM1) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_andorra_parishes.py

Reads   data/raw/andorra/geoboundaries_adm1/geoBoundaries-AND-ADM1.geojson   (7 parishes, Wikimedia Commons via
        geoBoundaries, public domain)
Writes  data/boundaries/ADPAR2007.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/ADPAR2007.regions.csv   (catalog for validate.py)

region_id = ISO 3166-2 code (geoBoundaries `shapeISO`: AD-02 Canillo ... AD-08 Escaldes-Engordany); level = parish
(the only level, drawn with the first-level regions of the countries outside NUTS); boundary_version ADPAR2007 (the
seven parishes, unchanged since Escaldes-Engordany was created in 1978; geoBoundaries says "year represented 2007").
name = the parish as written by the Departament d'Estadística (Catalan, with accents: "Sant Julià de Lòria");
name_en = empty (no English exonym: the map shows `name`).

Coordinates are snapped to a 5-decimal grid with shapely.set_precision; the result must be a valid coverage
(no gaps or overlaps; checked) for the shared-border simplification of build_dev_geojson.py.
"""
from __future__ import annotations

import csv
import json
import sys
import unicodedata
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import mapping

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW_GEO = schema.RAW_DIR / "andorra" / "geoboundaries_adm1" / "geoBoundaries-AND-ADM1.geojson"
BOUNDARY_VERSION = "ADPAR2007"
LEVEL = "parish"
GRID = 1e-5
# Parishes as written by the Departament d'Estadística (Catalan edition of its tables); matched to the geoBoundaries
# `shapeName` (no accents there) ignoring case and accents. The ISO 3166-2 code comes from geoBoundaries `shapeISO`.
PARISH_NAMES = ["Canillo", "Encamp", "Ordino", "La Massana", "Andorra la Vella", "Sant Julià de Lòria",
                "Escaldes-Engordany"]


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).strip().lower())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_andorra_parishes.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    by_fold = {fold(n): n for n in PARISH_NAMES}
    if sorted(fold(n) for n in g["shapeName"]) != sorted(by_fold) or g["shapeISO"].nunique() != len(g):
        raise ValueError(f"unexpected units: {sorted(g['shapeName'])}")
    names = {iso: by_fold[fold(n)] for iso, n in zip(g["shapeISO"], g["shapeName"])}
    g["geometry"] = shapely.set_precision(g.geometry.values, GRID)
    if not shapely.coverage_is_valid(g.geometry.values):
        raise ValueError("the first-level units are not a valid coverage after snapping")

    features, catalog = [], []
    for row in g.sort_values("shapeISO").itertuples():
        rid, name = row.shapeISO, names[row.shapeISO]
        name_en = ""
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "AD"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, "AD"))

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
    return 0


if __name__ == "__main__":
    sys.exit(main())
