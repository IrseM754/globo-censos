"""Belarus oblasts and Minsk city (geoBoundaries BLR ADM1) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_belarus_oblasts.py

Reads   data/raw/belarus/geoboundaries_adm1/geoBoundaries-BLR-ADM1.geojson   (7 units, CIESIN via geoBoundaries)
Writes  data/boundaries/BYOBL2005.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/BYOBL2005.regions.csv   (catalog for validate.py)
        data/boundaries/BYADM2019.geojson + .regions.csv   (country level, see below)

region_id = ISO 3166-2 code (geoBoundaries `shapeISO`: BY-BR, BY-HM, ...); level = oblast (Minsk city has
oblast status); boundary_version BYOBL2005 (geoBoundaries "year represented" 2005: the same 6 oblasts + Minsk
city as in the 2019 census tables). name = the unit's name as Belstat prints it in the 2019 census bulletins
(Russian); name_en = the geoBoundaries `shapeName` (English, as published there).

Country level (BYADM2019, level NUTS0; as Moldova's MDADM2024 and Armenia's AMADM2024): the whole of Belarus as one
unit "BY" = the union of the 7 units, for the Republic line that Belstat publishes in the same census tables (drawn
at the Countries level). name = the country as Belstat prints it («Республика Беларусь»), name_en = "Belarus".

Coordinates are snapped to a 5-decimal grid with shapely.set_precision, which keeps the 7 polygons a valid
coverage (no gaps or overlaps; checked) for the shared-border simplification of build_dev_geojson.py.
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

RAW_GEO = schema.RAW_DIR / "belarus" / "geoboundaries_adm1" / "geoBoundaries-BLR-ADM1.geojson"
BOUNDARY_VERSION = "BYOBL2005"
LEVEL = "oblast"
GRID = 1e-5
COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID = "BYADM2019", "NUTS0", "BY"
COUNTRY_NAME, COUNTRY_NAME_EN = "Республика Беларусь", "Belarus"
# ISO 3166-2 -> name as printed by Belstat in the 2019 census bulletins (column headings of the oblast tables).
BELSTAT_NAMES = {
    "BY-BR": "Брестская область",
    "BY-VI": "Витебская область",
    "BY-HO": "Гомельская область",
    "BY-HR": "Гродненская область",
    "BY-HM": "г.Минск",
    "BY-MI": "Минская область",
    "BY-MA": "Могилевская область",
}


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_belarus_oblasts.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    if sorted(g["shapeISO"]) != sorted(BELSTAT_NAMES):
        raise ValueError(f"unexpected units: {sorted(g['shapeISO'])}")
    g["geometry"] = shapely.set_precision(g.geometry.values, GRID)
    if not shapely.coverage_is_valid(g.geometry.values):
        raise ValueError("the oblasts are not a valid coverage after snapping")

    features, catalog = [], []
    for row in g.sort_values("shapeISO").itertuples():
        rid, name, name_en = row.shapeISO, BELSTAT_NAMES[row.shapeISO], row.shapeName
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "BY"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, "BY"))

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
    """BYADM2019: the whole country as one unit "BY" (union of the 6 oblasts and Minsk city, snapped to the same grid)."""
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
