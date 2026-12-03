"""ONS UK boundaries -> local authority (LAD 2023), ITL1 (2021) and nation (2023) geometry and region catalogs (Q25 = A).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_uk.py

Reads (data/raw/uk/ons_geography/, pipeline/download_boundaries_uk.py):
  LAD_MAY_2023_UK_BGC.geojson                     361 local authorities (LAD23CD/LAD23NM/LAD23NMW)
  ITL1_JAN_2021_UK_BGC.geojson                    12 ITL1 regions/nations (ITL121CD/ITL121NM)
  LAD23_LAU121_ITL321_ITL221_ITL121_UK_LU.json    LAD23 -> ITL1 lookup (one row per LAU1)
  CTRY_DEC_2023_UK_BGC.geojson                    4 countries/nations (CTRY23CD/CTRY23NM/CTRY23NMW)
Writes:
  data/boundaries/UKLAD2023.geojson / .regions.csv   level "local_authority", boundary_version UKLAD2023
  data/boundaries/UKLAD2023.itl2021.csv              region_id -> ITL121CD
  data/boundaries/UKITL2021.geojson / .regions.csv   level "ITL1", boundary_version UKITL2021
  data/boundaries/UKCTRY2023.geojson / .regions.csv  level "nation", boundary_version UKCTRY2023 (E92000001 England,
                                                     W92000004 Wales, S92000003 Scotland, N92000002 Northern Ireland)

region_id = ONS GSS code (E06/E07/E08/E09 England, W06 Wales, S12 Scotland, N09 Northern Ireland;
TLC..TLN for ITL1). name = ONS English name (LAD23NM / ITL121NM, as published); name_en left empty (the ONS
name is already English); the Welsh name (LAD23NMW) is kept as property name_cy in the GeoJSON.
Checks: 361 LADs (318 E+W, 32 S, 11 N), 12 ITL1, every LAD in exactly one ITL1, the 4 nation codes of
uk_nation.NATIONS. Each level is cleaned into an
exact coverage and simplified preserving shared borders (pipeline/simplify.py; BGC is already generalised to
20 m, the extra ~50 m step only drops redundant vertices), then rounded.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from simplify import clean_coverage, simplify_coverage  # noqa: E402
import uk_nation  # noqa: E402

RAW = schema.RAW_DIR / "uk" / "ons_geography"
LAD_GEO = RAW / "LAD_MAY_2023_UK_BGC.geojson"
ITL_GEO = RAW / "ITL1_JAN_2021_UK_BGC.geojson"
LOOKUP = RAW / "LAD23_LAU121_ITL321_ITL221_ITL121_UK_LU.json"
CTRY_GEO = RAW / "CTRY_DEC_2023_UK_BGC.geojson"
LAD_VERSION, LAD_LEVEL = "UKLAD2023", "local_authority"
ITL_VERSION, ITL_LEVEL = "UKITL2021", "ITL1"
CTRY_VERSION, CTRY_LEVEL = uk_nation.VERSION, uk_nation.LEVEL
COUNTRY = "UK"  # Eurostat/GISCO country code convention used by the other catalogs
EXPECTED_PREFIX_COUNTS = {"E": 296, "W": 22, "S": 32, "N": 11}
SIMPLIFY_DEG = 0.0005
COORD_DECIMALS = 5


def round_coords(obj, nd: int = COORD_DECIMALS):
    if isinstance(obj, float):
        return round(obj, nd)
    if isinstance(obj, (list, tuple)):
        return [round_coords(x, nd) for x in obj]
    return obj


def clean(s) -> str:
    return " ".join(str(s or "").split())


def lad_to_itl1(lookup: dict) -> dict[str, str]:
    """{LAD23CD: ITL121CD}; ValueError if a LAD maps to more than one ITL1."""
    out: dict[str, str] = {}
    for row in lookup["features"]:
        lad, itl = clean(row["LAD23CD"]), clean(row["ITL121CD"])
        if out.setdefault(lad, itl) != itl:
            raise ValueError(f"{lad} is in two ITL1 regions ({out[lad]}, {itl})")
    return out


def feature(geom: dict, props: dict) -> dict:
    return {"type": "Feature", "properties": props, "geometry": geom}


def simplify_level(features: list[dict]) -> None:
    """In place: snap to the output grid, clean into an exact coverage and simplify it as a whole.

    Snapping comes first: simplification only drops vertices, so the result stays on the grid and
    the final rounding (which only normalises the float text) cannot break the coverage."""
    snapped = shapely.set_precision([shape(f["geometry"]) for f in features], 10 ** -COORD_DECIMALS)
    geoms = clean_coverage(snapped)
    for f, g in zip(features, simplify_coverage(geoms, SIMPLIFY_DEG)):
        m = mapping(g)
        f["geometry"] = {"type": m["type"], "coordinates": round_coords(m["coordinates"])}


def write(version: str, features: list[dict], catalog: list[tuple]) -> None:
    features.sort(key=lambda f: f["properties"]["region_id"])
    geo = schema.BOUNDARIES_DIR / f"{version}.geojson"
    geo.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                              ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    cat = schema.BOUNDARIES_DIR / f"{version}.regions.csv"
    with cat.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows(sorted(catalog, key=lambda r: r[2]))
    print(f"Saved: {geo} ({len(features)} features, {geo.stat().st_size / 1e6:.2f} MB), {cat}")


def main() -> int:
    for p in (LAD_GEO, ITL_GEO, LOOKUP, CTRY_GEO):
        if not p.is_file():
            print(f"Missing {p}; run pipeline/download_boundaries_uk.py first")
            return 1
    lad = json.loads(LAD_GEO.read_text(encoding="utf-8"))["features"]
    itl = json.loads(ITL_GEO.read_text(encoding="utf-8"))["features"]
    l2i = lad_to_itl1(json.loads(LOOKUP.read_text(encoding="utf-8")))

    codes = [clean(f["properties"]["LAD23CD"]) for f in lad]
    counts = {k: sum(c.startswith(k) for c in codes) for k in EXPECTED_PREFIX_COUNTS}
    if counts != EXPECTED_PREFIX_COUNTS or len(set(codes)) != len(codes):
        raise ValueError(f"unexpected LAD code set: {counts}")
    itl_codes = {clean(f["properties"]["ITL121CD"]) for f in itl}
    if len(itl_codes) != 12:
        raise ValueError(f"expected 12 ITL1 regions, got {len(itl_codes)}")
    if set(l2i) != set(codes) or set(l2i.values()) != itl_codes:
        raise ValueError("LAD -> ITL1 lookup does not match the boundary files")

    feats, cat = [], []
    for f in lad:
        p = f["properties"]
        rid, name = clean(p["LAD23CD"]), clean(p["LAD23NM"])
        feats.append(feature(f["geometry"], {
            "region_id": rid, "level": LAD_LEVEL, "boundary_version": LAD_VERSION, "name": name,
            "name_en": "", "name_cy": clean(p.get("LAD23NMW")), "country": COUNTRY, "itl1": l2i[rid]}))
        cat.append((LAD_VERSION, LAD_LEVEL, rid, name, "", COUNTRY))
    simplify_level(feats)
    write(LAD_VERSION, feats, cat)

    feats, cat = [], []
    for f in itl:
        p = f["properties"]
        rid, name = clean(p["ITL121CD"]), clean(p["ITL121NM"])
        feats.append(feature(f["geometry"], {
            "region_id": rid, "level": ITL_LEVEL, "boundary_version": ITL_VERSION, "name": name,
            "name_en": "", "country": COUNTRY}))
        cat.append((ITL_VERSION, ITL_LEVEL, rid, name, "", COUNTRY))
    simplify_level(feats)
    write(ITL_VERSION, feats, cat)

    ctry = json.loads(CTRY_GEO.read_text(encoding="utf-8"))["features"]
    if {clean(f["properties"]["CTRY23CD"]) for f in ctry} != set(uk_nation.NATIONS) or len(ctry) != 4:
        raise ValueError("unexpected country code set in the Countries boundaries")
    feats, cat = [], []
    for f in ctry:
        p = f["properties"]
        rid, name = clean(p["CTRY23CD"]), clean(p["CTRY23NM"])
        feats.append(feature(f["geometry"], {
            "region_id": rid, "level": CTRY_LEVEL, "boundary_version": CTRY_VERSION, "name": name,
            "name_en": "", "name_cy": clean(p.get("CTRY23NMW")), "country": COUNTRY}))
        cat.append((CTRY_VERSION, CTRY_LEVEL, rid, name, "", COUNTRY))
    simplify_level(feats)
    write(CTRY_VERSION, feats, cat)

    corr = schema.BOUNDARIES_DIR / f"{LAD_VERSION}.itl2021.csv"
    with corr.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["region_id", "itl1"])
        w.writerows(sorted(l2i.items()))
    print(f"Saved: {corr}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
