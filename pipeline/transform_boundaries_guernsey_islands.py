"""Bailiwick of Guernsey outline (geoBoundaries GGY ADM0) -> three island units and region catalog.

Usage:  .venv/Scripts/python.exe pipeline/transform_boundaries_guernsey_islands.py

Reads   data/raw/guernsey/geoboundaries_adm0/geoBoundaries-GGY-ADM0.geojson   (Sentinel-2 land cover via geoBoundaries,
        CC BY 4.0; pipeline/download_boundaries_guernsey_islands.py)
Writes  data/boundaries/GGISL2021.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/GGISL2021.regions.csv   (catalog for validate.py)

The Electronic Census figures cover "Guernsey" = the islands of Guernsey, Herm, Jethou and Lihou; Alderney and Sark
are outside them (QUESTIONS.md Q45 = A: Guernsey as one unit, Alderney and Sark "no data"). geoBoundaries has the
Bailiwick as one multipolygon (45 parts), so its parts are assigned by position (criterion checked against the
part list: every part north of 49.6 N is Alderney with Burhou and the Casquets; of the rest, every part east of
2.415 W is Sark with Brecqhou; the remaining parts are Guernsey, Lihou, Herm, Jethou and their islets):

  GG-GSY  Guernsey   (Guernsey, Herm, Jethou, Lihou)
  GG-ALD  Alderney
  GG-SRK  Sark       (with Brecqhou)

Codes are ours (ISO 3166-2 has no subdivisions of GG); level = island; boundary_version GGISL2021 (geoBoundaries
"year represented 2021"). Coordinates are snapped to a 5-decimal grid with shapely.set_precision.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import MultiPolygon, mapping

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW_GEO = schema.RAW_DIR / "guernsey" / "geoboundaries_adm0" / "geoBoundaries-GGY-ADM0.geojson"
BOUNDARY_VERSION = "GGISL2021"
LEVEL = "island"
GUERNSEY, ALDERNEY, SARK = "GG-GSY", "GG-ALD", "GG-SRK"
NAMES = {GUERNSEY: "Guernsey", ALDERNEY: "Alderney", SARK: "Sark"}
ALDERNEY_MIN_LAT = 49.6
SARK_MIN_LON = -2.415
GRID = 1e-5


def unit_of(part) -> str:
    p = part.representative_point()
    if p.y > ALDERNEY_MIN_LAT:
        return ALDERNEY
    return SARK if p.x > SARK_MIN_LON else GUERNSEY


def split(geom) -> dict[str, MultiPolygon]:
    parts: dict[str, list] = {k: [] for k in NAMES}
    for part in getattr(geom, "geoms", [geom]):
        parts[unit_of(part)].append(part)
    out = {}
    for k, ps in parts.items():
        if not ps:
            raise ValueError(f"no part for {k}")
        g = shapely.set_precision(MultiPolygon(ps), GRID)
        if not g.is_valid or g.is_empty:
            raise ValueError(f"invalid geometry for {k}")
        out[k] = g
    return out


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_guernsey_islands.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    if len(g) != 1 or g.iloc[0]["shapeGroup"] != "GGY":
        raise ValueError(f"expected one GGY feature, got {list(g.get('shapeGroup', []))}")
    units = split(g.geometry.iloc[0])
    area = gpd.GeoSeries(list(units.values()), index=list(units), crs=4326).to_crs(3035).area / 1e6
    # Sanity check on the split: Guernsey island (~65 km2) + Herm/Jethou/Lihou is by far the largest unit.
    if not area[GUERNSEY] > 60 > area[ALDERNEY] > area[SARK] > 3:
        raise ValueError(f"unexpected unit areas {area.round(2).to_dict()}")
    feats, rows = [], []
    for rid, geom in units.items():
        props = {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                 "name": NAMES[rid], "name_en": "", "country": "GG"}
        feats.append({"type": "Feature", "geometry": mapping(geom), "properties": props})
        rows.append([BOUNDARY_VERSION, LEVEL, rid, NAMES[rid], "", "GG"])
        print(f"{rid} {NAMES[rid]}: {len(geom.geoms)} parts, {area[rid]:.2f} km2")
    geo_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": feats},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({geo_path.stat().st_size / 1e3:.1f} kB)")
    cat_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows(rows)
    print(f"Saved: {cat_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
