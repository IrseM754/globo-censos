"""Derived boundaries: Cyprus districts of the 2021 census (CYSTAT), dissolved from the official GISCO LAU 2024
communities.

CYSTAT publishes the 2021 census by district, and table 1891213E lists every municipality/community of each
district with its official code, which is the GISCO LAU code (`CY_<code>`). GISCO has no district layer, so each
district unit is the union of the LAU 2024 polygons of the communities CYSTAT lists under that district (the outer
boundary is official; only internal lines disappear).

The census covers only the area under the effective control of the Government of the Republic of Cyprus. LAU 2024
communities that the census table does not list (those in the area not enumerated, and a few deserted villages in
the government-controlled area, which have no enumerated population) have no census figures: they are dissolved
into one unit `CY_DX` "Areas without 2021 census figures", drawn as "no data" (never given the district's figures).
QUESTIONS.md Q36.

region_id: `CY_D<CYSTAT district code>` (1 Lefkosia, 3 Ammochostos, 4 Larnaka, 5 Lemesos, 6 Pafos) and `CY_DX`;
level = district; boundary_version CYDIST2021; name = CYSTAT's district name (English edition, title case);
name_en empty (the CYSTAT name is shown). `derived` = True, `components` = number of LAU polygons.

Reads   data/boundaries/LAU2024.geojson, data/raw/cyprus/cystat_census2021/1891213E.json
Writes  data/boundaries/CYDIST2021.geojson, data/boundaries/CYDIST2021.regions.csv

Usage: python transform_boundaries_cyprus_districts.py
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

BOUNDARY_VERSION = "CYDIST2021"
LEVEL = "district"
LAU_GEOJSON = schema.BOUNDARIES_DIR / "LAU2024.geojson"
HIERARCHY = schema.RAW_DIR / "cyprus" / "cystat_census2021" / "1891213E.json"
NO_FIGURES_ID = "CY_DX"
NO_FIGURES_NAME = "Areas without 2021 census figures"
GRID = 1e-5


def district_id(code: str) -> str:
    return f"CY_D{code}"


def hierarchy(path: Path = HIERARCHY) -> dict[str, dict]:
    """{district code: {"name": str, "communities": [4-digit codes]}} from the first dimension of table 1891213E,
    where each "<NAME> DISTRICT" entry (1-digit code) is followed by its municipalities/communities."""
    ds = json.loads(path.read_bytes().decode("utf-8-sig"))
    dim = ds["dimension"][ds["id"][0]]["category"]
    out: dict[str, dict] = {}
    current = None
    for code in sorted(dim["index"], key=dim["index"].get):
        label = dim["label"][code].strip()
        if code == "TOTAL":
            continue
        if len(code) == 1:
            if not label.endswith(" DISTRICT"):
                raise ValueError(f"unexpected district label {label!r}")
            current = code
            out[code] = {"name": label[: -len(" DISTRICT")].title(), "communities": []}
        elif len(code) == 4 and current is not None:
            if code[0] != current:
                raise ValueError(f"community {code} listed under district {current}")
            out[current]["communities"].append(code)
        else:
            raise ValueError(f"unexpected code {code!r}")
    return out


def main() -> int:
    if not HIERARCHY.is_file():
        print(f"Missing {HIERARCHY}; run pipeline/download_cystat_cyprus.py first")
        return 1
    districts = hierarchy()
    lau = gpd.read_file(LAU_GEOJSON, where="region_id LIKE 'CY_%'").set_index("region_id")
    lau["geometry"] = shapely.set_precision(lau.geometry.values, GRID)
    if not shapely.coverage_is_valid(lau.geometry.values):
        raise ValueError("the Cyprus LAU 2024 polygons are not a valid coverage after snapping")
    listed = {f"CY_{c}": d for d, v in districts.items() for c in v["communities"]}
    missing = sorted(set(listed) - set(lau.index))
    if missing:
        raise ValueError(f"communities of the census not in LAU 2024: {missing}")
    lau["unit"] = [district_id(listed[r]) if r in listed else NO_FIGURES_ID for r in lau.index]

    features, catalog = [], []
    names = {district_id(d): v["name"] for d, v in districts.items()} | {NO_FIGURES_ID: NO_FIGURES_NAME}
    for unit in sorted(names):
        part = lau[lau["unit"] == unit]
        if part.empty:
            raise ValueError(f"{unit}: no LAU polygon")
        geom = shapely.set_precision(part.geometry.union_all(), GRID)
        features.append({"type": "Feature", "geometry": mapping(geom),
                         "properties": {"region_id": unit, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                                        "name": names[unit], "name_en": "", "country": "CY", "derived": True,
                                        "components": int(len(part))}})
        catalog.append((BOUNDARY_VERSION, LEVEL, unit, names[unit], "", "CY"))
        print(f"{unit} {names[unit]}: {len(part)} LAU polygons")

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
