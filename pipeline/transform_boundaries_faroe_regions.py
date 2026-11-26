"""Faroe Islands regions (OpenStreetMap sýslur) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_faroe_regions.py

Reads   data/raw/faroe/osm_sysla/sysla_<relation>.osm.xml   (six OSM relations, admin_level 6, ODbL)
Writes  data/boundaries/FOSYS2026.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/FOSYS2026.regions.csv   (catalog for validate.py)
        data/boundaries/FOADM2026.geojson + .regions.csv   (the whole Faroe Islands, see below)

Each relation is assembled from its member ways (outer rings polygonized, inner rings cut out). The OSM sýslur follow
the coastline (land only: the six add up to ~1 398 km², the area of the islands), so no clipping is needed.

The units are the six sýslur, matched to the places of usual residence of the 2011 census of Hagstova Føroya
(QUESTIONS.md Q41 = A): Norðoyar, Eysturoy, Vágar, Sandoy and Suðuroy one to one, and Streymoy = the census units
N-streymoy + S-streymoy (added in transform_hagstova_faroe.py). There are no official codes for these units, so
region_id is a code of ours, "FO-" + two letters (FO-NO, FO-EY, FO-ST, FO-VA, FO-SA, FO-SU); name = the unit as
written by Hagstova ("Streymoy" for the added one); name_en empty (the same names are used in English). Level =
region (drawn with the first-level regions of the countries outside NUTS); boundary_version FOSYS2026 (OSM state as
downloaded in 2026).

Whole Faroe Islands (QUESTIONS.md Q69 = 1): the population register of Hagstova (birth country, citizenship) is
published for the whole country only, so it is drawn on one polygon at the country level: the union of the six
sýslur (a derived boundary, same ODbL source), region_id "FO", level NUTS0, boundary_version FOADM2026, name and
name_en from the tags of the OSM country relation 52939 (name, name:en).

Coordinates are snapped to a 5-decimal grid with shapely.set_precision; the result must be a valid coverage (no gaps or
overlaps; checked) for the shared-border simplification of build_dev_geojson.py.
"""
from __future__ import annotations

import csv
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import shapely
from shapely.geometry import LineString, mapping
from shapely.ops import polygonize, unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "faroe" / "osm_sysla"
BOUNDARY_VERSION = "FOSYS2026"
LEVEL = "region"
GRID = 1e-5
COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION = "FO", "NUTS0", "FOADM2026"
# OSM relation -> (region_id, name as written by Hagstova, OSM name checked).
UNITS = {
    "3729316": ("FO-NO", "Norðoyar", "Norðoya sýsla"),
    "3731148": ("FO-EY", "Eysturoy", "Eysturoyar sýsla"),
    "3729343": ("FO-ST", "Streymoy", "Streymoyar sýsla"),
    "3729300": ("FO-VA", "Vágar", "Vága sýsla"),
    "1423027": ("FO-SA", "Sandoy", "Sandoyar sýsla"),
    "3729247": ("FO-SU", "Suðuroy", "Suðuroyar sýsla"),
}


def relation_geometry(path: Path, rid: str):
    """(OSM name, polygon) of relation `rid` from an OSM API "full" answer."""
    root = ET.parse(path).getroot()
    nodes = {n.get("id"): (float(n.get("lon")), float(n.get("lat"))) for n in root.iter("node")}
    ways = {w.get("id"): [nodes[nd.get("ref")] for nd in w.iter("nd")] for w in root.iter("way")}
    rel = next(r for r in root.iter("relation") if r.get("id") == rid)
    name = next(t.get("v") for t in rel.iter("tag") if t.get("k") == "name")
    rings: dict[str, list] = {"outer": [], "inner": []}
    for m in rel.iter("member"):
        if m.get("type") == "way":
            role = m.get("role") or "outer"
            if role not in rings:
                raise ValueError(f"relation {rid}: unexpected role {role!r}")
            rings[role].append(LineString(ways[m.get("ref")]))
    geom = unary_union(list(polygonize(unary_union(rings["outer"]))))
    if rings["inner"]:
        geom = geom.difference(unary_union(list(polygonize(unary_union(rings["inner"])))))
    return name, geom


def main() -> int:
    missing = [rid for rid in UNITS if not (RAW / f"sysla_{rid}.osm.xml").is_file()]
    if missing:
        print(f"Missing OSM relations {missing} in {RAW}; run pipeline/download_boundaries_faroe_regions.py first")
        return 1
    features, catalog, geoms = [], [], []
    for rid, (code, name, osm_name) in sorted(UNITS.items(), key=lambda kv: kv[1][0]):
        got, geom = relation_geometry(RAW / f"sysla_{rid}.osm.xml", rid)
        if got != osm_name:
            raise ValueError(f"relation {rid}: name {got!r}, expected {osm_name!r}")
        geom = shapely.set_precision(geom, GRID)
        if geom.is_empty or not geom.is_valid:
            raise ValueError(f"relation {rid}: empty or invalid geometry")
        geoms.append(geom)
        features.append({"type": "Feature", "geometry": mapping(geom),
                         "properties": {"region_id": code, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                                        "name": name, "name_en": "", "country": "FO"}})
        catalog.append((BOUNDARY_VERSION, LEVEL, code, name, "", "FO"))
    if not shapely.coverage_is_valid(geoms):
        raise ValueError("the regions are not a valid coverage after snapping")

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
    write_country(geoms)
    return 0


def write_country(geoms: list) -> None:
    """The whole Faroe Islands (union of the sýslur) as FOADM2026, named after the OSM country relation."""
    root = ET.parse(RAW / "country_52939.osm.xml").getroot()
    rel = next(r for r in root.iter("relation") if r.get("id") == "52939")
    tags = {t.get("k"): t.get("v") for t in rel.iter("tag")}
    name, name_en = tags["name"], tags["name:en"]
    geom = shapely.set_precision(unary_union(geoms), GRID)
    if geom.is_empty or not geom.is_valid:
        raise ValueError("whole Faroe Islands: empty or invalid geometry")
    props = {"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION,
             "name": name, "name_en": name_en, "country": "FO"}
    geo_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": mapping(geom), "properties": props}]}, ensure_ascii=False,
        separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerow([COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID, name, name_en, "FO"])
    print(f"Saved: {cat_path}")


if __name__ == "__main__":
    sys.exit(main())
