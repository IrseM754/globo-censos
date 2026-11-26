"""Moldova first-level units (geoBoundaries MDA ADM1) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_moldova_raions.py

Reads   data/raw/moldova/geoboundaries_adm1/geoBoundaries-MDA-ADM1.geojson   (37 units, UNHCR/OCHA via geoBoundaries)
Writes  data/boundaries/MDRAI2020.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/MDRAI2020.regions.csv   (catalog for validate.py)
        data/boundaries/MDADM2024.geojson + .regions.csv   (country level, see below)

region_id = ISO 3166-2 code (geoBoundaries `shapeISO`: MD-CU, MD-AN, ...); level = raion (the municipalities of
Chisinau, Balti and Bender, ATU Gagauzia and the Left Bank units are first-level units like the 32 raioane);
boundary_version MDRAI2020 (geoBoundaries "year represented" 2020: the same units as in the 2014 census tables).
name = the unit's name as the National Bureau of Statistics prints it in the 2014 census tables
(Caracteristici_populatie_*_RPL_2014_rom_rus_eng.xls); Bender and the Left Bank are not enumerated, so their name is
the BNS wording of the footnote "Fara raioanele de Est si municipiul Bender". name_en is left empty (the official
name is shown) except for those two and Gagauzia, where the geoBoundaries `shapeName` (English, as published there)
is used (Q33).

Country level (MDADM2024, level NUTS0; QUESTIONS.md Q69 applied to Moldova): the 2024 census publishes country of
birth and citizenship for the whole enumerated territory only, so they are drawn on one polygon, "MD" = the union of
the enumerated units (every unit but Bender and the Left Bank), named as the BNS prints the country in its census
annexes ("Republica Moldova" / "Republic of Moldova"); Bender (MD-BD) and the Left Bank (MD-SN) are repeated at that
level with their own geometry, so they stay grey "no data" when the country level is drawn.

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

RAW_GEO = schema.RAW_DIR / "moldova" / "geoboundaries_adm1" / "geoBoundaries-MDA-ADM1.geojson"
BOUNDARY_VERSION = "MDRAI2020"
LEVEL = "raion"
GRID = 1e-5
# ISO 3166-2 -> name as printed by the BNS in the 2014 census tables (Bender, Left Bank: footnote wording).
BNS_NAMES = {
    "MD-CU": "Mun. Chişinău",
    "MD-BA": "Mun. Bălţi",
    "MD-AN": "Anenii Noi",
    "MD-BS": "Basarabeasca",
    "MD-BR": "Briceni",
    "MD-CA": "Cahul",
    "MD-CT": "Cantemir",
    "MD-CL": "Călăraşi",
    "MD-CS": "Căuşeni",
    "MD-CM": "Cimişlia",
    "MD-CR": "Criuleni",
    "MD-DO": "Donduşeni",
    "MD-DR": "Drochia",
    "MD-DU": "Dubăsari",
    "MD-ED": "Edineţ",
    "MD-FA": "Făleşti",
    "MD-FL": "Floreşti",
    "MD-GL": "Glodeni",
    "MD-HI": "Hânceşti",
    "MD-IA": "Ialoveni",
    "MD-LE": "Leova",
    "MD-NI": "Nisporeni",
    "MD-OC": "Ocniţa",
    "MD-OR": "Orhei",
    "MD-RE": "Rezina",
    "MD-RI": "Râşcani",
    "MD-SI": "Sângerei",
    "MD-SO": "Soroca",
    "MD-ST": "Străşeni",
    "MD-SD": "Şoldăneşti",
    "MD-SV": "Ştefan Vodă",
    "MD-TA": "Taraclia",
    "MD-TE": "Teleneşti",
    "MD-UN": "Ungheni",
    "MD-GA": "U.T.A. Găgăuzia",
    "MD-BD": "Municipiul Bender",
    "MD-SN": "Raioanele de Est",
}
# Units whose English display name is the geoBoundaries shapeName (Q33); the rest show the official name.
EN_FROM_GEOBOUNDARIES = {"MD-GA", "MD-BD", "MD-SN"}
# Not enumerated by the 2014 census (drawn as "no data").
NOT_ENUMERATED = {"MD-BD", "MD-SN"}
COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID = "MDADM2024", "NUTS0", "MD"
COUNTRY_NAME, COUNTRY_NAME_EN = "Republica Moldova", "Republic of Moldova"   # BNS census annexes (ro / en editions)


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_moldova_raions.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    if sorted(g["shapeISO"]) != sorted(BNS_NAMES):
        raise ValueError(f"unexpected units: {sorted(g['shapeISO'])}")
    g["geometry"] = shapely.set_precision(g.geometry.values, GRID)
    if not shapely.coverage_is_valid(g.geometry.values):
        raise ValueError("the first-level units are not a valid coverage after snapping")

    features, catalog = [], []
    for row in g.sort_values("shapeISO").itertuples():
        rid, name = row.shapeISO, BNS_NAMES[row.shapeISO]
        name_en = row.shapeName if rid in EN_FROM_GEOBOUNDARIES else ""
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "MD"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, "MD"))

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
    """MDADM2024: the enumerated territory as one unit "MD", plus Bender and the Left Bank as they are."""
    enumerated = g[~g["shapeISO"].isin(NOT_ENUMERATED)]
    units = [(COUNTRY_ID, COUNTRY_NAME, COUNTRY_NAME_EN,
              shapely.set_precision(shapely.union_all(enumerated.geometry.values), GRID))]
    for row in g[g["shapeISO"].isin(NOT_ENUMERATED)].sort_values("shapeISO").itertuples():
        units.append((row.shapeISO, BNS_NAMES[row.shapeISO], row.shapeName, row.geometry))
    if not shapely.coverage_is_valid([u[3] for u in units]):
        raise ValueError("the country-level units are not a valid coverage")
    features = [{"type": "Feature", "geometry": mapping(geom),
                 "properties": {"region_id": rid, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION,
                                "name": name, "name_en": name_en, "country": "MD"}}
                for rid, name, name_en, geom in units]
    geo_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({len(features)} features, {geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows((COUNTRY_VERSION, COUNTRY_LEVEL, rid, name, name_en, "MD") for rid, name, name_en, _ in units)
    print(f"Saved: {cat_path}")


if __name__ == "__main__":
    sys.exit(main())
