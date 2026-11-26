"""Derived boundary: Austrian municipalities merged after the LAU 2024 reference date (criterion of QUESTIONS.md
Q26.1 = A and Q27 = A: dissolve the official LAU 2024 polygons of each merger).

The Statistik Austria population tables of 1 January 2026 (download_statistik_austria.py) use the municipal division
of their reference date, while GISCO LAU 2024 still has the earlier municipalities. A merger shows up in the table as
a municipality code (Gemeindekennziffer) that LAU 2024 does not have, while some LAU 2024 codes of the same political
district (first three digits) are missing from the table. In the 2026 table this is Fürstenfeld (62280), formed from
Fürstenfeld (62267) and Söchau (62252). This script dissolves the LAU 2024 polygons of the missing codes into one unit
with the new official code. The outer boundary is official (GISCO LAU 2024); only the internal line disappears.
Marked as derived geometry (`derived` property, own boundary version ATMERGE2026) until GISCO publishes LAU with the
merger.

Writes:
  data/boundaries/ATMERGE2026.geojson      (region_id, level, boundary_version, name, name_en, country, nuts3,
                                            derived, components, municipality)
  data/boundaries/ATMERGE2026.regions.csv  (boundary_version, level, region_id, name, name_en, country)

Usage: python transform_boundaries_austria_mergers.py   (needs data/boundaries/LAU2024.geojson and the raw table)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statistik_austria as at  # noqa: E402

VERSION = "ATMERGE2026"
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


def table_municipalities() -> dict[str, str]:
    """{Gemeindekennziffer: name} of the municipalities listed in the newest table."""
    path, _ = at.workbook()
    df = pd.read_excel(path, sheet_name=at.SHEETS["citizenship_country"], header=None, engine="odf")
    code = df[0].astype(str).str.strip()
    m = code.str.fullmatch(r"\d{5}")
    return dict(zip(code[m], df.loc[m, 1].astype(str).str.strip()))


def mergers() -> dict[str, list[str]]:
    """{new code: [LAU 2024 codes dissolved into it]}; one new code per political district."""
    table = table_municipalities()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_codes = {r[3:] for r in lau.loc[lau["country"] == "AT", "region_id"]}
    new = sorted(set(table) - lau_codes)
    gone = sorted(lau_codes - set(table))
    out: dict[str, list[str]] = {}
    for c in new:
        comps = [g for g in gone if g[:3] == c[:3]]
        if not comps or sum(n[:3] == c[:3] for n in new) != 1:
            raise ValueError(f"cannot tell the components of {c} {table[c]}: missing codes {gone}")
        out[c] = comps
    if sorted(g for v in out.values() for g in v) != gone:
        raise ValueError(f"LAU 2024 codes missing from the table without a new code: {gone}")
    return out


def build() -> tuple[dict, pd.DataFrame]:
    table = table_municipalities()
    features, catalog = [], []
    for code, comps in mergers().items():
        ids = [f"AT_{c}" for c in comps]
        g = gpd.read_file(LAU_GEOJSON, where="region_id IN (" + ", ".join(f"'{i}'" for i in ids) + ")")
        if sorted(g["region_id"]) != ids:
            raise ValueError(f"LAU 2024 components not found: {sorted(g['region_id'])}")
        if g["nuts3"].nunique() != 1:
            raise ValueError("components lie in different NUTS3 regions")
        union = g.geometry.union_all()
        parts = g.to_crs(3035).area.sum()
        whole = gpd.GeoSeries([union], crs=g.crs).to_crs(3035).area.iloc[0]
        if abs(whole - parts) / parts > 0.001:
            raise ValueError(f"dissolve changed the area: {whole} vs {parts}")
        rid = f"AT_{code}"
        name = table[code]
        props = dict(region_id=rid, level="LAU", boundary_version=VERSION, name=name, name_en="", country="AT",
                     nuts3=g["nuts3"].iloc[0], derived=True, components=ids, municipality=code)
        geom = json.loads(gpd.GeoSeries([union], crs=g.crs).to_json())["features"][0]["geometry"]
        geom["coordinates"] = round_coords(geom["coordinates"])
        features.append({"type": "Feature", "geometry": geom, "properties": props})
        catalog.append(dict(boundary_version=VERSION, level="LAU", region_id=rid, name=name, name_en="", country="AT"))
    if not features:
        raise ValueError("no merged municipalities: nothing to derive")
    return {"type": "FeatureCollection", "features": features}, pd.DataFrame(catalog)


def main() -> int:
    fc, catalog = build()
    OUT_GEOJSON.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    catalog.to_csv(OUT_CSV, index=False)
    for f in fc["features"]:
        print(f["properties"]["components"], "->", f["properties"]["region_id"], f["properties"]["name"])
    print(OUT_GEOJSON, OUT_GEOJSON.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
