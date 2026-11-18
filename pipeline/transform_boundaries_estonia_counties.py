"""Estonian county boundaries (EHAK, raw WFS GeoJSON) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_estonia_counties.py

Reads:
  data/raw/estonia/ehak_counties/maakondade_piirid.geojson     (official Land Board boundaries)
  data/raw/estonia/stat_census2021/RL21423.meta.en.json         (Statistics Estonia English county names)
Writes:
  data/boundaries/EHAK2017.geojson       (region_id, level, boundary_version, name, name_en, country)
  data/boundaries/EHAK2017.regions.csv   (catalog for validate.py)

boundary_version EHAK2017: every county version in the source began between 2013 and 2017 and is still in
force (checked), i.e. the county division of the 2017 administrative reform, valid on the 2021 census
moment. region_id = "EE_<EHAK county code>" (e.g. EE_0037 = Harju maakond), level = county.
name = official Estonian name (`maakond`); name_en = Statistics Estonia's English label of the same county
in its census tables (e.g. "Harju county"). Geometry is simplified for web display (tolerance
SIMPLIFY_DEG, topology preserved per polygon) and coordinates rounded to 5 decimals.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

from shapely.geometry import mapping, shape

ROOT = Path(__file__).resolve().parent.parent
RAW_GEO = ROOT / "data" / "raw" / "estonia" / "ehak_counties" / "maakondade_piirid.geojson"
RAW_NAMES = ROOT / "data" / "raw" / "estonia" / "stat_census2021" / "RL21423.meta.en.json"
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
BOUNDARY_VERSION = "EHAK2017"
LEVEL = "county"
N_COUNTIES = 15
SIMPLIFY_DEG = 0.0005  # ~30-55 m at Estonian latitudes
COORD_DECIMALS = 5
COUNTY_CODE_RE = re.compile(r"00(\d{2})0000000000")


def round_coords(obj, nd: int = COORD_DECIMALS):
    if isinstance(obj, float):
        return round(obj, nd)
    if isinstance(obj, (list, tuple)):
        return [round_coords(x, nd) for x in obj]
    return obj


def english_names(meta: dict) -> dict[str, str]:
    """{EHAK county code: English label} from a Statistics Estonia table's metadata."""
    v = next(x for x in meta["variables"] if x["code"] == "Elukoht")
    out = {}
    for code, text in zip(v["values"], v["valueTexts"]):
        if m := COUNTY_CODE_RE.fullmatch(code):
            out[f"00{m.group(1)}"] = " ".join(text.split())
    return out


def check_versions(props: list[dict]) -> None:
    """Every county version must have begun by 2017 and still be in force."""
    for p in props:
        if p.get("vers_lopp") or str(p.get("vers_algus", ""))[:4] > "2017":
            raise ValueError(f"county {p.get('ehak_kood')} version not valid for 2017-2021: "
                             f"{p.get('vers_algus')} - {p.get('vers_lopp')}")


def main() -> int:
    for p in (RAW_GEO, RAW_NAMES):
        if not p.is_file():
            print(f"Missing {p}; run the download scripts first")
            return 1
    raw = json.loads(RAW_GEO.read_text(encoding="utf-8"))
    names_en = english_names(json.loads(RAW_NAMES.read_text(encoding="utf-8-sig")))
    props = [f["properties"] for f in raw["features"]]
    check_versions(props)
    if len(props) != N_COUNTIES or set(names_en) != {p["ehak_kood"] for p in props}:
        raise ValueError(f"expected the {N_COUNTIES} counties of the census tables, got "
                         f"{sorted(p['ehak_kood'] for p in props)}")
    features, catalog = [], []
    for f in raw["features"]:
        p = f["properties"]
        rid, name = f"EE_{p['ehak_kood']}", " ".join(p["maakond"].split())
        geom = shape(f["geometry"]).simplify(SIMPLIFY_DEG, preserve_topology=True)
        g = mapping(geom)
        features.append({
            "type": "Feature",
            "geometry": {"type": g["type"], "coordinates": round_coords(g["coordinates"])},
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": names_en[p["ehak_kood"]], "country": "EE"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, names_en[p["ehak_kood"]], "EE"))

    BOUNDARIES_DIR.mkdir(parents=True, exist_ok=True)
    geo_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({len(features)} features, {geo_path.stat().st_size / 1e6:.1f} MB)")
    cat_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows(sorted(catalog, key=lambda r: r[2]))
    print(f"Saved: {cat_path} ({len(catalog)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
