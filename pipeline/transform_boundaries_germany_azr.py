"""Derived boundaries: German Kreise that the Central Register of Foreigners (AZR) publishes only together,
QUESTIONS.md Q65 = B.

Destatis table 12521-13 (statistical report "Ausländische Bevölkerung 2025", see
data/raw/deutschland/destatis_azr2025/SOURCE.md) publishes one row for Kassel city + Landkreis Kassel (one foreigners'
office) and one for Cottbus + Spree-Neiße, and the Saarland only as a whole. This script dissolves the official
NUTS 2024 polygons of each group (GISCO, data/boundaries/NUTS2024.geojson) into one unit, so the published figure is
drawn over exactly the territory it covers; nothing is split. The outer boundary is official; only the internal lines
disappear. Marked as derived geometry (`derived` property, own boundary version DEAZR2025).

The groups are read from the AZR transform (transform_destatis_azr.merged_groups()), so a new grouping in a later
report shows up here; the Saarland group equals the NUTS 2 region DEC0 (checked: same six Kreise).

region_id: `DEAZR-<NUTS 3 codes joined by "-">`, e.g. DEAZR-DE731-DE734; name = the NUTS 2024 names of its Kreise
joined by " + " (table 12521-13 labels these rows only with a short key such as "Kassel_Stadt"), or the name of the
NUTS 2 region when the group is exactly one (Saarland).

Writes:
  data/boundaries/DEAZR2025.geojson      (region_id, level, boundary_version, name, name_en, country, derived,
                                          components)
  data/boundaries/DEAZR2025.regions.csv  (boundary_version, level, region_id, name, name_en, country)

Usage: python transform_boundaries_germany_azr.py   (needs data/boundaries/NUTS2024.geojson)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_destatis_azr as azr  # noqa: E402

VERSION = azr.DERIVED_VERSION
NUTS_GEOJSON = schema.BOUNDARIES_DIR / "NUTS2024.geojson"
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
    groups = azr.merged_groups()
    if not groups:
        raise ValueError("no Kreise published together: nothing to derive")
    allnuts = gpd.read_file(NUTS_GEOJSON)
    allnuts = allnuts[allnuts["region_id"].str.startswith("DE")]
    nuts = allnuts[allnuts["level"] == "NUTS3"]
    nuts2 = allnuts[allnuts["level"] == "NUTS2"].set_index("region_id")["name"]
    features, catalog = [], []
    for members in groups:
        g = nuts[nuts["region_id"].isin(members)]
        if sorted(g["region_id"]) != sorted(members):
            raise ValueError(f"NUTS 2024 components not found: {members} vs {sorted(g['region_id'])}")
        union = g.geometry.union_all()
        parts = g.to_crs(3035).area.sum()
        whole = gpd.GeoSeries([union], crs=g.crs).to_crs(3035).area.iloc[0]
        if abs(whole - parts) / parts > 0.001:
            raise ValueError(f"dissolve changed the area of {members}: {whole} vs {parts}")
        rid = azr.derived_id(members)
        whole_n2 = [n2 for n2 in nuts2.index if set(nuts.loc[nuts["region_id"].str.startswith(n2), "region_id"]) == set(members)]
        name = nuts2[whole_n2[0]] if whole_n2 else " + ".join(g.sort_values("region_id")["name"])
        props = dict(region_id=rid, level="NUTS3", boundary_version=VERSION, name=name, name_en="", country="DE",
                     derived=True, components=sorted(members))
        geom = json.loads(gpd.GeoSeries([union], crs=g.crs).to_json())["features"][0]["geometry"]
        geom["coordinates"] = round_coords(geom["coordinates"])
        features.append({"type": "Feature", "geometry": geom, "properties": props})
        catalog.append(dict(boundary_version=VERSION, level="NUTS3", region_id=rid, name=name, name_en="",
                            country="DE"))
    return {"type": "FeatureCollection", "features": features}, pd.DataFrame(catalog)


def main() -> int:
    fc, catalog = build()
    OUT_GEOJSON.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    catalog.to_csv(OUT_CSV, index=False)
    print(OUT_GEOJSON, OUT_GEOJSON.stat().st_size, "bytes;", catalog["region_id"].tolist())
    return 0


if __name__ == "__main__":
    sys.exit(main())
