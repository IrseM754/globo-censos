"""Derived boundary: Finnish municipalities merged after the LAU 2024 reference date, QUESTIONS.md Q27 = A.

The Statistics Finland tables use the regional division of 1 January 2026, while GISCO LAU 2024 still has the
earlier municipalities. transform_statfi_finland.merged_municipalities() finds the municipalities whose territory
changed (population on 31 Dec 2023 in that year's division, table 11rf, vs in the tables' division, 11re); in 2026
this is Pertunmaa (588) joined to Mäntyharju (507). This script dissolves the official LAU 2024 polygons of those
municipalities into one unit holding the municipality that still exists in the tables' division.
The outer boundary is official (GISCO LAU 2024); only the internal line disappears. Marked as derived geometry
(`derived` property, own boundary version FIMERGE2026) until GISCO publishes LAU with the merger.

region_id: `FI_<number of the surviving municipality>M` (FI_507M); name = its label in the Statistics Finland
table (11rm), checked against the LAU 2024 name of the same number.

Writes:
  data/boundaries/FIMERGE2026.geojson      (region_id, level, boundary_version, name, name_en, country, nuts3,
                                            derived, components, municipality)
  data/boundaries/FIMERGE2026.regions.csv  (boundary_version, level, region_id, name, name_en, country)

Usage: python transform_boundaries_finland_mergers.py   (needs data/boundaries/LAU2024.geojson)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statfi_finland as fi  # noqa: E402

VERSION = "FIMERGE2026"
LAU_GEOJSON = schema.BOUNDARIES_DIR / "LAU2024.geojson"
OUT_GEOJSON = schema.BOUNDARIES_DIR / f"{VERSION}.geojson"
OUT_CSV = schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv"
COORD_DECIMALS = 5


def round_coords(obj, nd: int = COORD_DECIMALS):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), nd) for x in obj]
        return [round_coords(o, nd) for o in obj]
    return obj


def build() -> tuple[dict, pd.DataFrame]:
    merged = sorted(fi.merged_municipalities())
    if not merged:
        raise ValueError("no merged municipalities: nothing to derive")
    _, _, areas, _ = fi.read_extract("11rm", fi.LANG)
    current = {fi.MUNI_RE.match(c).group(1): label for c, label in areas.items() if fi.MUNI_RE.match(c)}
    survivors = [n for n in merged if n in current]
    # One survivor = one merger; several would need the official merger list to split the group.
    if len(survivors) != 1:
        raise ValueError(f"merged municipalities {merged}: survivors {survivors} (need exactly one)")
    survivor = survivors[0]
    comps = [f"FI_{n}" for n in merged]
    ids = ", ".join(f"'{c}'" for c in comps)
    g = gpd.read_file(LAU_GEOJSON, where=f"region_id IN ({ids})")
    if sorted(g["region_id"]) != comps:
        raise ValueError(f"LAU 2024 components not found: {sorted(g['region_id'])}")
    if g["nuts3"].nunique() != 1:
        raise ValueError("components lie in different NUTS3 regions")
    name = current[survivor]
    lau_name = g.set_index("region_id").loc[f"FI_{survivor}", "name"]
    if fi.norm(name) not in {fi.norm(x) for x in str(lau_name).split(" / ")}:
        raise ValueError(f"{survivor}: table label {name!r} != LAU {lau_name!r}")
    union = g.geometry.union_all()
    parts = g.to_crs(3067).area.sum()
    whole = gpd.GeoSeries([union], crs=g.crs).to_crs(3067).area.iloc[0]
    if abs(whole - parts) / parts > 0.001:
        raise ValueError(f"dissolve changed the area: {whole} vs {parts}")
    rid = f"FI_{survivor}M"
    props = dict(region_id=rid, level="LAU", boundary_version=VERSION, name=name, name_en="", country="FI",
                 nuts3=g["nuts3"].iloc[0], derived=True, components=comps, municipality=survivor)
    geom = json.loads(gpd.GeoSeries([union], crs=g.crs).to_json())["features"][0]["geometry"]
    geom["coordinates"] = round_coords(geom["coordinates"])
    fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": geom, "properties": props}]}
    catalog = pd.DataFrame([dict(boundary_version=VERSION, level="LAU", region_id=rid, name=name, name_en="",
                                 country="FI")])
    return fc, catalog


def main() -> int:
    fc, catalog = build()
    OUT_GEOJSON.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    catalog.to_csv(OUT_CSV, index=False)
    print(OUT_GEOJSON, OUT_GEOJSON.stat().st_size, "bytes;", fc["features"][0]["properties"]["components"],
          "->", catalog["region_id"].tolist())
    return 0


if __name__ == "__main__":
    sys.exit(main())
