"""Georgia self-governed units (OCHA COD-AB admin 2, source Geostat) -> municipal geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_georgia_municipalities.py

Reads   data/raw/georgia/ocha_cod_ab/geo_admin_boundaries.shp.zip   (layer geo_admin2, 70 units)
Writes  data/boundaries/GEMUN2019.geojson       (region_id, level, boundary_version, name, name_en, country, region)
        data/boundaries/GEMUN2019.regions.csv   (catalog for validate.py)

The 2024 census tables (Geostat) publish 63 self-governed units below the regions: 4 self-governed cities
(Batumi, Kutaisi, Poti, Rustavi) and 59 municipalities (Tbilisi is a first-level unit with no municipal split, drawn
by the region level). COD-AB admin 2 still splits seven of those municipalities into the former self-governed town
and its municipality (Ozurgeti, Telavi, Mtskheta, Ambrolauri, Zugdidi, Akhaltsikhe, Gori: merged back into one
municipality by the 2017 reform, as in the census tables). Those seven pairs are dissolved into one polygon each
(MERGED: geometry only, no figure is touched), which keeps the P-code of the municipality. 70 - 7 = 63 units, one
per census row (checked by transform_geostat_georgia_census2024.py).

region_id = COD-AB P-code; level = municipality (shown with the LAU level of Europe, over the first-level regions of
data/boundaries/GEADM2019, which show through in Tbilisi, Abkhazia and the Tskhinvali region); boundary_version
GEMUN2019 (COD-AB v01, units valid from 2019-10-18). name = COD-AB Georgian name (`adm2_name1`), name_en = COD-AB
English name (`adm2_name`); region = the P-code of the first-level unit.

Coordinates are snapped to the same 5-decimal grid as the regions; the result must be a valid coverage.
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
from transform_boundaries_georgia_regions import GRID, RAW_ZIP  # noqa: E402

BOUNDARY_VERSION = "GEMUN2019"
LEVEL = "municipality"
UNITS = 70
# former self-governed town P-code -> municipality P-code it was merged into (2017)
MERGED = {
    "GE2311": "GE2325",  # Ozurgeti City -> Ozurgeti
    "GE2911": "GE2930",  # Telavi City -> Telavi
    "GE3211": "GE3229",  # Mtskheta City -> Mtskheta
    "GE3511": "GE3523",  # Ambrolauri City -> Ambrolauri
    "GE3811": "GE3825",  # Zugdidi City -> Zugdidi
    "GE4111": "GE4129",  # Akhaltsikhe City -> Akhaltsikhe
    "GE4711": "GE4724",  # Gori City -> Gori
}


def load() -> gpd.GeoDataFrame:
    """The 63 census units: COD-AB admin 2 with the MERGED pairs dissolved."""
    g = gpd.read_file(f"zip://{RAW_ZIP.as_posix()}!geo_admin2.shp")
    if len(g) != UNITS or g["adm2_pcode"].duplicated().any():
        raise ValueError(f"expected {UNITS} distinct units, got {len(g)}")
    if g.crs is None or g.crs.to_epsg() != 4326:
        raise ValueError(f"unexpected CRS {g.crs}")
    codes = set(g["adm2_pcode"])
    for town, muni in MERGED.items():
        if town not in codes or muni not in codes:
            raise ValueError(f"MERGED pair {town} -> {muni} not in COD-AB")
        t, m = (g.loc[g["adm2_pcode"] == c].iloc[0] for c in (town, muni))
        if t["adm1_pcode"] != m["adm1_pcode"] or not str(t["adm2_name"]).startswith(str(m["adm2_name"])):
            raise ValueError(f"MERGED pair {town} ({t['adm2_name']}) -> {muni} ({m['adm2_name']}) does not match")
    g["geometry"] = shapely.set_precision(g.geometry.values, GRID)
    g["unit"] = g["adm2_pcode"].map(lambda c: MERGED.get(c, c))
    geoms = g.groupby("unit")["geometry"].apply(lambda s: shapely.union_all(s.values))
    attrs = g[g["adm2_pcode"] == g["unit"]].set_index("unit")[["adm2_name", "adm2_name1", "adm1_pcode"]]
    out = gpd.GeoDataFrame(attrs.join(geoms), geometry="geometry", crs=g.crs).reset_index()
    out["geometry"] = shapely.set_precision(out.geometry.values, GRID)
    if len(out) != UNITS - len(MERGED):
        raise ValueError(f"expected {UNITS - len(MERGED)} units after dissolving, got {len(out)}")
    if not shapely.coverage_is_valid(out.geometry.values):
        raise ValueError("the municipalities are not a valid coverage after snapping")
    return out.sort_values("unit").reset_index(drop=True)


def main() -> int:
    if not RAW_ZIP.is_file():
        print(f"Missing {RAW_ZIP}; run pipeline/download_boundaries_georgia_regions.py first")
        return 1
    g = load()
    features, catalog = [], []
    for row in g.itertuples():
        rid, name, name_en = row.unit, row.adm2_name1.strip(), row.adm2_name.strip()
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "GE", "region": row.adm1_pcode},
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
