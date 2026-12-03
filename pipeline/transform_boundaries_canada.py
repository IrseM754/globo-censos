"""Canadian boundaries (raw StatCan GeoJSON) -> geometry + region catalogue (data/boundaries/).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_canada.py [--country-only]

Reads (from pipeline/download_boundaries_canada.py):
  data/raw/canada/statcan_cbf2021/lcd_000b21s_e.geojson
  data/raw/canada/statcan_cbf2021/lpr_000b21s_e.geojson
Writes (one file per level, same boundary_version so levels can be switched — Q3):
  data/boundaries/CA2021_census_division.geojson / .regions.csv   (priority level)
  data/boundaries/CA2021_province.geojson        / .regions.csv
  data/boundaries/CA2021_country.geojson         / .regions.csv   (Canada as one unit)

StatCan publishes no boundary file for Canada as a whole (the 2021 Cartographic Boundary Files service has no
country layer), so the country polygon is the dissolve (geometric union) of the cleaned province/territory
polygons. Only the geometry is merged; the figures of the `country` level are the ones StatCan publishes for
Canada (Census Profile geography "Canada", code 01), never sums of provinces.

The raw files are the cartographic boundary files (clipped to the shoreline), generalised by the
server polygon by polygon; each level is cleaned here into an exact coverage (no slivers or overlaps
between neighbours) and snapped to a ~1 m grid.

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
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simplify import clean_coverage  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw" / "canada" / "statcan_cbf2021"
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
BOUNDARY_VERSION = "CA2021"
COORD_DECIMALS = 5  # ~1 m; keeps the files manageable
# The server generalises each polygon on its own (~50 m), which leaves slivers and overlaps
# along shared borders; cleaning merges gaps narrower than this into a neighbour.
GAP_WIDTH_DEG = 0.0006
# level -> (raw file, id field, official-name field, English-name field or None)
LEVELS = {
    "census_division": ("lcd_000b21s_e.geojson", "CDUID", "CDNAME", None),
    "province": ("lpr_000b21s_e.geojson", "PRUID", "PRNAME", "PRENAME"),
}


def transform_one(level: str, raw_name: str, id_field: str, name_field: str,
                  name_en_field: str | None) -> None:
    raw_path = RAW_DIR / raw_name
    if not raw_path.is_file():
        print(f"Missing {raw_path}; run pipeline/download_boundaries_canada.py first")
        return
    gdf = gpd.read_file(raw_path).to_crs(4326)
    # Server-side generalisation can produce a few self-intersections; repair them.
    # ("structure" also copes with rings collapsed to lines by the generalisation.)
    gdf["geometry"] = gdf.geometry.apply(
        lambda g: g if g.is_valid else shapely.make_valid(g, method="structure", keep_collapsed=False))
    # Snap to a ~1 m grid; set_precision keeps the result valid (islets smaller than the grid vanish).
    gdf["geometry"] = shapely.set_precision(gdf.geometry.values, 10 ** -COORD_DECIMALS)
    # Exact coverage: identical shared borders, no overlaps (pipeline/simplify.py).
    gdf["geometry"] = clean_coverage(gdf.geometry.values, gap_width=GAP_WIDTH_DEG)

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


# Canada as one unit: StatCan's geographic code for Canada in the census profiles (ALT_GEO_CODE / GEO_CODE "01")
# and its 2021 DGUID.
COUNTRY_ID, COUNTRY_DGUID, COUNTRY_NAME = "01", "2021A000011124", "Canada"


def transform_country() -> None:
    """CA2021_country = dissolve of the cleaned CA2021_province polygons (geometry only)."""
    prov_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_province.geojson"
    if not prov_path.is_file():
        print(f"Missing {prov_path}; transform the provinces first")
        return
    gdf = gpd.read_file(prov_path)
    if len(gdf) != 13:
        raise ValueError(f"{prov_path.name}: {len(gdf)} provinces/territories, expected 13")
    geom = shapely.union_all(gdf.geometry.values)
    geom = shapely.set_precision(geom, 10 ** -COORD_DECIMALS)
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    level = "country"
    feature = {
        "type": "Feature", "geometry": geom.__geo_interface__,
        "properties": {"region_id": COUNTRY_ID, "level": level, "boundary_version": BOUNDARY_VERSION,
                       "name": COUNTRY_NAME, "name_en": None, "dguid": COUNTRY_DGUID, "pruid": None},
    }
    geo_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]}, ensure_ascii=False),
                        encoding="utf-8")
    print(f"Saved: {geo_path} (1 feature)")
    csv_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.regions.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en"])
        w.writerow([BOUNDARY_VERSION, level, COUNTRY_ID, COUNTRY_NAME, ""])
    print(f"Saved: {csv_path} (1 row)")


def main(argv: list[str] | None = None) -> int:
    """With --country-only, only rebuild CA2021_country from the existing province file."""
    argv = sys.argv[1:] if argv is None else argv
    BOUNDARIES_DIR.mkdir(parents=True, exist_ok=True)
    if "--country-only" not in argv:
        for level, args in LEVELS.items():
            transform_one(level, *args)
    transform_country()
    return 0


if __name__ == "__main__":
    sys.exit(main())
