"""Derived boundary: Madona municipality as merged on 1 July 2025 (Madona + Varakļāni), QUESTIONS.md Q17 = 1A.

Latvia's population register tables for 1 January 2026 publish the merged municipality (CSP area code
LV0038001, "Madonas novads (no 01.07.2025.)"), while GISCO LAU 2024 still has Madona (LV_0038000) and
Varakļāni (LV_0055000) as two units. This script dissolves those two official LAU 2024 polygons into one.
The outer boundary is official (GISCO LAU 2024); only the internal line disappears. It is marked as derived
geometry (`derived` property, own boundary version LVMERGE2025) until GISCO publishes LAU with the merger.

Names: the Latvian and English labels of LV0038001 as published by the CSP (read from the raw register
extract, data/raw/latvija/csp_register/IRE031.{lv,en}.json).

Writes:
  data/boundaries/LVMERGE2025.geojson      (1 feature: region_id, level, boundary_version, name, name_en,
                                            country, nuts3, derived, components)
  data/boundaries/LVMERGE2025.regions.csv  (boundary_version, level, region_id, name, name_en, country)

Usage: python transform_boundaries_latvia_madona.py   (needs data/boundaries/LAU2024.geojson)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

VERSION = "LVMERGE2025"
REGION_ID = "LV_0038001"
CSP_CODE = "LV0038001"
COMPONENTS = ("LV_0038000", "LV_0055000")  # Madonas novads, Varakļānu novads (LAU 2024)
LAU_GEOJSON = schema.BOUNDARIES_DIR / "LAU2024.geojson"
CSP_RAW = schema.RAW_DIR / "latvija" / "csp_register"
OUT_GEOJSON = schema.BOUNDARIES_DIR / f"{VERSION}.geojson"
OUT_CSV = schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv"
COORD_DECIMALS = 5


def csp_label(lang: str) -> str:
    js = json.loads((CSP_RAW / f"IRE031.{lang}.json").read_text(encoding="utf-8-sig"))
    return " ".join(js["dimension"]["AREA"]["category"]["label"][CSP_CODE].split())


def round_coords(obj, nd: int = COORD_DECIMALS):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), nd) for x in obj]
        return [round_coords(o, nd) for o in obj]
    return obj


def build() -> tuple[dict, pd.DataFrame]:
    ids = ", ".join(f"'{c}'" for c in COMPONENTS)
    g = gpd.read_file(LAU_GEOJSON, where=f"region_id IN ({ids})")
    if sorted(g["region_id"]) != sorted(COMPONENTS):
        raise ValueError(f"LAU 2024 components not found: {sorted(g['region_id'])}")
    if g["nuts3"].nunique() != 1:
        raise ValueError("components lie in different NUTS3 regions")
    merged = g.geometry.union_all()
    # The dissolved area must equal the sum of the parts (no gap or overlap between official polygons
    # beyond coordinate rounding).
    parts = g.to_crs(3059).area.sum()
    whole = gpd.GeoSeries([merged], crs=g.crs).to_crs(3059).area.iloc[0]
    if abs(whole - parts) / parts > 0.001:
        raise ValueError(f"dissolve changed the area: {whole} vs {parts}")
    name, name_en = csp_label("lv"), csp_label("en")
    props = dict(region_id=REGION_ID, level="LAU", boundary_version=VERSION, name=name, name_en=name_en,
                 country="LV", nuts3=g["nuts3"].iloc[0], derived=True, components=list(COMPONENTS))
    geom = json.loads(gpd.GeoSeries([merged], crs=g.crs).to_json())["features"][0]["geometry"]
    geom["coordinates"] = round_coords(geom["coordinates"])
    fc = {"type": "FeatureCollection",
          "features": [{"type": "Feature", "geometry": geom, "properties": props}]}
    catalog = pd.DataFrame([dict(boundary_version=VERSION, level="LAU", region_id=REGION_ID, name=name,
                                 name_en=name_en, country="LV")])
    return fc, catalog


def main() -> int:
    fc, catalog = build()
    OUT_GEOJSON.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    catalog.to_csv(OUT_CSV, index=False)
    print(OUT_GEOJSON, OUT_GEOJSON.stat().st_size, "bytes;", catalog.to_dict("records"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
