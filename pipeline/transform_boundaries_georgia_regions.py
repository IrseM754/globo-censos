"""Georgia first-level units (OCHA COD-AB, source Geostat) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_georgia_regions.py

Reads   data/raw/georgia/ocha_cod_ab/geo_admin_boundaries.shp.zip   (layer geo_admin1, 13 units)
Writes  data/boundaries/GEADM2019.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/GEADM2019.regions.csv   (catalog for validate.py)
        data/boundaries/GEADM2024.geojson + .regions.csv   (country level, see below)

region_id = Geostat / COD-AB P-code (GE11 Tbilisi, GE15 Adjara, ...; the "Provisional Administration" unit has no
ISO 3166-2 code, so the P-codes are used for every unit); level = region (Tbilisi and the autonomous republics
are first-level units like the 9 mkhare); boundary_version GEADM2019 (units valid from 2019-10-18, version v01:
the same first-level units as in the 2014 census tables).
name = the Georgian name (COD-AB `adm1_name1`, Geostat's wording); name_en = the English name of COD-AB
(`adm1_name`), shown on the map, except where NAME_EN_OVERRIDES replaces it (QUESTIONS.md Q34 = 1B: the
"Provisional Administration" is shown as "Tskhinvali Region (South Ossetia)", the descriptive English form).

Country level (GEADM2024, level NUTS0; as Moldova's MDADM2024, QUESTIONS.md Q69): the 2024 census publishes country
of birth and citizenship for the whole of Georgia only, so they are drawn on one polygon, "GE" = the union of the
enumerated units (every first-level unit but Abkhazia and the Provisional Administration), named as Geostat prints the
country in those tables ("საქართველო" / "Georgia"); Abkhazia (GE12) and the Provisional Administration (GE48) are
repeated at that level with their own geometry, so they stay grey "no data" when the country level is drawn.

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

RAW_ZIP = schema.RAW_DIR / "georgia" / "ocha_cod_ab" / "geo_admin_boundaries.shp.zip"
BOUNDARY_VERSION = "GEADM2019"
LEVEL = "region"
GRID = 1e-5
# P-code -> English region label of the Geostat 2014 census tables (PxWeb, `en`).
CENSUS_NAMES = {
    "GE11": "C. Tbilisi",
    "GE15": "Autonomous Republic of Adjara",
    "GE23": "Guria",
    "GE26": "Imereti",
    "GE29": "Kakheti",
    "GE32": "Mtskheta-Mtianeti",
    "GE35": "Racha-Lechkhumi and Kvemo Svaneti",
    "GE38": "Samegrelo-Zemo Svaneti",
    "GE41": "Samtskhe-Javakheti",
    "GE44": "Kvemo Kartli",
    "GE47": "Shida Kartli",
}
# Not enumerated by the 2014 census (drawn as "no data"): Abkhazia and the Provisional Administration
# (Tskhinvali region / former South Ossetian autonomous oblast).
NOT_ENUMERATED = {"GE12", "GE48"}
# English names shown instead of COD-AB's (QUESTIONS.md Q34 = 1B); the Georgian official name stays in `name`.
NAME_EN_OVERRIDES = {"GE48": ("Provisional Administration", "Tskhinvali Region (South Ossetia)")}
COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID = "GEADM2024", "NUTS0", "GE"
COUNTRY_NAME, COUNTRY_NAME_EN = "საქართველო", "Georgia"   # Geostat 2024 census migration tables (ka / en editions)


def main() -> int:
    if not RAW_ZIP.is_file():
        print(f"Missing {RAW_ZIP}; run pipeline/download_boundaries_georgia_regions.py first")
        return 1
    g = gpd.read_file(f"zip://{RAW_ZIP.as_posix()}!geo_admin1.shp")
    if sorted(g["adm1_pcode"]) != sorted(set(CENSUS_NAMES) | NOT_ENUMERATED):
        raise ValueError(f"unexpected units: {sorted(g['adm1_pcode'])}")
    if g.crs is None or g.crs.to_epsg() != 4326:
        raise ValueError(f"unexpected CRS {g.crs}")
    g["geometry"] = shapely.set_precision(g.geometry.values, GRID)
    if not shapely.coverage_is_valid(g.geometry.values):
        raise ValueError("the first-level units are not a valid coverage after snapping")

    features, catalog = [], []
    for row in g.sort_values("adm1_pcode").itertuples():
        rid, name, name_en = row.adm1_pcode, row.adm1_name1.strip(), row.adm1_name.strip()
        if rid in NAME_EN_OVERRIDES:
            expected, name_en_new = NAME_EN_OVERRIDES[rid]
            if name_en != expected:
                raise ValueError(f"{rid}: COD-AB English name is now {name_en!r}; review NAME_EN_OVERRIDES")
            name_en = name_en_new
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "GE"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, "GE"))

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
    write_country(g, {f["properties"]["region_id"]: f["properties"] for f in features})
    return 0


def write_country(g, props: dict[str, dict]) -> None:
    """GEADM2024: the enumerated territory as one unit "GE", plus Abkhazia and the Provisional Administration."""
    enumerated = g[~g["adm1_pcode"].isin(NOT_ENUMERATED)]
    units = [(COUNTRY_ID, COUNTRY_NAME, COUNTRY_NAME_EN,
              shapely.set_precision(shapely.union_all(enumerated.geometry.values), GRID))]
    for row in g[g["adm1_pcode"].isin(NOT_ENUMERATED)].sort_values("adm1_pcode").itertuples():
        p = props[row.adm1_pcode]
        units.append((row.adm1_pcode, p["name"], p["name_en"], row.geometry))
    if not shapely.coverage_is_valid([u[3] for u in units]):
        raise ValueError("the country-level units are not a valid coverage")
    features = [{"type": "Feature", "geometry": mapping(geom),
                 "properties": {"region_id": rid, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION,
                                "name": name, "name_en": name_en, "country": "GE"}}
                for rid, name, name_en, geom in units]
    geo_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({len(features)} features, {geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows((COUNTRY_VERSION, COUNTRY_LEVEL, rid, name, name_en, "GE") for rid, name, name_en, _ in units)
    print(f"Saved: {cat_path}")


if __name__ == "__main__":
    sys.exit(main())
