"""Armenia first-level units (OCHA COD-AB, source Government of Armenia) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_armenia_marzes.py

Reads   data/raw/armenia/ocha_cod_ab/arm_admin_boundaries.shp.zip   (layer arm_admin1, 11 units)
Writes  data/boundaries/AMADM2023.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/AMADM2023.regions.csv   (catalog for validate.py)
        data/boundaries/AMADM2024.geojson + .regions.csv   (country level, see below)

region_id = COD-AB P-code (AM01 Yerevan, AM02 Aragatsotn, ...); level = marz (Yerevan city is a first-level unit
like the 10 marzes); boundary_version AMADM2023 (units valid from 2023-10-02, version v01: the same first-level
units as the marz tables of the 2022 census).
name = the Armenian name (COD-AB `adm1_name1`); name_en = the English name of COD-AB (`adm1_name`), shown on the map.

Country level (AMADM2024, level NUTS0; as Georgia's GEADM2024 and Moldova's MDADM2024): the ILCS 2024 survey of
Armstat publishes country of birth for the Republic of Armenia as a whole only (QUESTIONS.md Q70 = 1), so it is drawn
on one polygon, "AM" = the union of the 11 first-level units, named as Armstat prints the country in that table
("Republic of Armenia", English edition; no Armenian edition of the table is published) / "Armenia".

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

RAW_ZIP = schema.RAW_DIR / "armenia" / "ocha_cod_ab" / "arm_admin_boundaries.shp.zip"
BOUNDARY_VERSION = "AMADM2023"
LEVEL = "marz"
GRID = 1e-5
COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID = "AMADM2024", "NUTS0", "AM"
COUNTRY_NAME, COUNTRY_NAME_EN = "Republic of Armenia", "Armenia"   # Armstat, Migration Snapshot 2024, table 5
# P-code -> COD-AB English name (= the unit names of download_armstat_armenia.MARZ_PAGES).
UNITS = {
    "AM01": "Yerevan",
    "AM02": "Aragatsotn",
    "AM03": "Ararat",
    "AM04": "Armavir",
    "AM05": "Gegharkunik",
    "AM06": "Lori",
    "AM07": "Kotayk",
    "AM08": "Shirak",
    "AM09": "Syunik",
    "AM10": "Vayots Dzor",
    "AM11": "Tavush",
}


def main() -> int:
    if not RAW_ZIP.is_file():
        print(f"Missing {RAW_ZIP}; run pipeline/download_boundaries_armenia_marzes.py first")
        return 1
    g = gpd.read_file(f"zip://{RAW_ZIP.as_posix()}!arm_admin1.shp")
    if dict(zip(g["adm1_pcode"], g["adm1_name"].str.strip())) != UNITS:
        raise ValueError(f"unexpected units: {sorted(zip(g['adm1_pcode'], g['adm1_name']))}")
    if g.crs is None or g.crs.to_epsg() != 4326:
        raise ValueError(f"unexpected CRS {g.crs}")
    g["geometry"] = shapely.set_precision(g.geometry.values, GRID)
    if not shapely.coverage_is_valid(g.geometry.values):
        raise ValueError("the first-level units are not a valid coverage after snapping")

    features, catalog = [], []
    for row in g.sort_values("adm1_pcode").itertuples():
        rid, name, name_en = row.adm1_pcode, row.adm1_name1.strip(), row.adm1_name.strip()
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "AM"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, "AM"))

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
    """AMADM2024: the whole of Armenia as one unit "AM" (union of the 11 first-level units)."""
    geom = shapely.set_precision(shapely.union_all(g.geometry.values), GRID)
    feature = {"type": "Feature", "geometry": mapping(geom),
               "properties": {"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION,
                              "name": COUNTRY_NAME, "name_en": COUNTRY_NAME_EN, "country": "AM"}}
    geo_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} (1 feature, {geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerow((COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID, COUNTRY_NAME, COUNTRY_NAME_EN, "AM"))
    print(f"Saved: {cat_path}")


if __name__ == "__main__":
    sys.exit(main())
