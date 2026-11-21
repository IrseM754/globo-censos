"""Derived boundaries: Swiss communes changed by mutations since 1 January 2024, QUESTIONS.md Q26.1 = A.

The FSO STATPOP tables (31 December 2025) use the commune state of 2025, while GISCO LAU 2024 still has the
communes of 1 January 2024. The official list of mutations of the FSO historicised commune register
(data/raw/switzerland/bfs_statpop/mutations.csv, 1 Jan 2024 - 31 Dec 2025, including territory exchanges) says
which LAU 2024 communes (`InitialCode`) became which current communes (`TerminalCode`). Mutations that share a
commune are grouped (chains, where a commune created in one mutation changes again in a later one, are rejected);
each group is one derived unit: the dissolved official LAU 2024 polygons of all its initial communes, holding
exactly its terminal communes.
  - Merger (one terminal commune, e.g. Turgi + Baden -> Baden): the unit is the new commune, named as the FSO.
  - Territory exchange between communes that both still exist (Kloten/Nürensdorf, Neuendorf/Oberbuchsiten): no
    LAU 2024 polygon matches either current commune, but their union does; the unit is the union of the two,
    named "<A> + <B>", and its data are the sum of both communes.
The outer boundary is official (GISCO LAU 2024); only internal lines disappear. Marked as derived geometry
(`derived` property, own boundary version CHMERGE2025) until GISCO publishes LAU with these changes.

region_id: `CH_CH<smallest terminal FSO number, 4 digits>M` (the M marks a derived unit; the plain code
`CH_CH<number>` stays the LAU 2024 polygon, which keeps 'no data').

Writes:
  data/boundaries/CHMERGE2025.geojson      (region_id, level, boundary_version, name, name_en, country, nuts3,
                                            derived, components, communes)
  data/boundaries/CHMERGE2025.regions.csv  (boundary_version, level, region_id, name, name_en, country)

Usage: python transform_boundaries_switzerland_mergers.py   (needs data/boundaries/LAU2024.geojson)
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

VERSION = "CHMERGE2025"
MUTATIONS = schema.RAW_DIR / "switzerland" / "bfs_statpop" / "mutations.csv"
LAU_GEOJSON = schema.BOUNDARIES_DIR / "LAU2024.geojson"
OUT_GEOJSON = schema.BOUNDARIES_DIR / f"{VERSION}.geojson"
OUT_CSV = schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv"
COORD_DECIMALS = 5


def lau_id(number: str) -> str:
    return f"CH_CH{int(number):04d}"


def groups() -> list[dict]:
    """[{initial: {code: name}, terminal: {code: name}}] from the mutation list, chained by shared communes."""
    rows = list(csv.DictReader(io.StringIO(MUTATIONS.read_bytes().decode("utf-8-sig"))))
    if not rows:
        raise ValueError("empty mutation list")
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x

    for r in rows:   # union-find over communes ("i"=initial, "t"=terminal) linked by a mutation
        parent[find("i" + r["InitialCode"])] = find("m" + r["MutationNumber"])
        parent[find("t" + r["TerminalCode"])] = find("m" + r["MutationNumber"])
    out: dict[str, dict] = {}
    for r in rows:
        g = out.setdefault(find("m" + r["MutationNumber"]), {"initial": {}, "terminal": {}, "mutations": set()})
        g["initial"][r["InitialCode"]] = r["InitialName"]
        g["terminal"][r["TerminalCode"]] = r["TerminalName"]
        g["mutations"].add(r["MutationNumber"])
    # Chains: an intermediate commune (terminal of one mutation, initial of another) is not a current commune.
    result = list(out.values())
    for g in result:
        for other in result:
            if other is not g and set(g["terminal"]) & set(other["initial"]):
                raise ValueError(f"chained mutations {sorted(g['mutations'])} / {sorted(other['mutations'])}: "
                                 "not handled")
    return result


def round_coords(obj, nd: int = COORD_DECIMALS):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), nd) for x in obj]
        return [round_coords(o, nd) for o in obj]
    return obj


def build() -> tuple[dict, pd.DataFrame]:
    lau = gpd.read_file(LAU_GEOJSON, where="region_id LIKE 'CH_%'")
    lau = lau.set_index("region_id")
    features, catalog, seen = [], [], set()
    for g in sorted(groups(), key=lambda g: min(int(c) for c in g["terminal"])):
        comps = sorted(lau_id(c) for c in g["initial"])
        missing = [c for c in comps if c not in lau.index]
        if missing:
            raise ValueError(f"mutations {sorted(g['mutations'])}: not in LAU 2024: {missing}")
        if seen & set(comps):
            raise ValueError(f"LAU polygon in two derived units: {seen & set(comps)}")
        seen |= set(comps)
        part = lau.loc[comps]
        if part["nuts3"].nunique() != 1:
            raise ValueError(f"mutations {sorted(g['mutations'])}: components in different cantons")
        merged = part.geometry.union_all()
        parts_area = part.to_crs(2056).area.sum()
        whole = gpd.GeoSeries([merged], crs=lau.crs).to_crs(2056).area.iloc[0]
        if abs(whole - parts_area) / parts_area > 0.001:
            raise ValueError(f"mutations {sorted(g['mutations'])}: dissolve changed the area {whole} vs {parts_area}")
        terms = sorted(g["terminal"], key=int)
        rid = f"{lau_id(terms[0])}M"
        name = " + ".join(g["terminal"][t] for t in terms)
        props = dict(region_id=rid, level="LAU", boundary_version=VERSION, name=name, name_en="",
                     country="CH", nuts3=part["nuts3"].iloc[0], derived=True, components=comps,
                     communes=[lau_id(t) for t in terms])
        geom = json.loads(gpd.GeoSeries([merged], crs=lau.crs).to_json())["features"][0]["geometry"]
        geom["coordinates"] = round_coords(geom["coordinates"])
        features.append({"type": "Feature", "geometry": geom, "properties": props})
        catalog.append(dict(boundary_version=VERSION, level="LAU", region_id=rid, name=name, name_en="",
                            country="CH"))
    return {"type": "FeatureCollection", "features": features}, pd.DataFrame(catalog)


def main() -> int:
    fc, catalog = build()
    OUT_GEOJSON.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    catalog.to_csv(OUT_CSV, index=False)
    print(OUT_GEOJSON, OUT_GEOJSON.stat().st_size, "bytes;", len(catalog), "units,",
          sum(len(f["properties"]["components"]) for f in fc["features"]), "LAU 2024 polygons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
