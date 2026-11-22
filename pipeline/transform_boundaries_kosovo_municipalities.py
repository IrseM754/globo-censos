"""Kosovo municipalities (geoBoundaries XKX ADM2) -> geometry, region catalog and municipality -> NUTS3 table.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_kosovo_municipalities.py

Reads:
  data/raw/kosovo/geoboundaries_adm2/geoBoundaries-XKX-ADM2.geojson   (38 municipalities, OSM-derived)
  data/raw/kosovo/kas_census2024/census2024_05.{sq,en}.json           (KAS municipality items and labels)
  data/boundaries/NUTS2024.geojson                                     (GISCO NUTS 2024, 1:1M)
Writes:
  data/boundaries/XKMUN2017.geojson        (region_id, level, boundary_version, name, name_en, country, nuts3)
  data/boundaries/XKMUN2017.regions.csv    (catalog for validate.py)
  data/boundaries/XKMUN2017.nuts2024.csv   (region_id -> NUTS3 2024 code, with the overlap share)

region_id = "XK_<KAS municipality item code, 2 digits>" (the code of the municipality in the KAS census
tables, 01 Deçan ... 38 Mitrovicë e Veriut); level = municipality; boundary_version XKMUN2017 (geoBoundaries
"year represented" 2017: the 38 municipalities in force since 2013, the same 38 as in the 2024 census).

Names: geoBoundaries uses OSM names ("Municipality of Peja", "Drenas", "North Mitrovica"), KAS the Albanian
indefinite form ("Pejë", "Gllogoc", "Mitrovicë e Veriut"). Matching folds diacritics, drops the article-like
final -a/-ë and uses the explicit ALIASES below for the names that differ otherwise; it must be one-to-one
over all 38 (checked). name = KAS Albanian label (as published), name_en = KAS English label.

NUTS3: Eurostat publishes no municipality -> NUTS3 correspondence and no NUTS3 population for Kosovo, so each
municipality is assigned to the NUTS 2024 region its polygon overlaps most (equal-area EPSG:3035). Checked:
every municipality has >= MIN_OVERLAP of its area in one region, each of the 7 regions gets at least one
municipality, and the union of each region's municipalities covers >= MIN_COVER of the region's area (the
tolerances kept from the 1:20M era; 1:1M fits them better). Geometry is simplified for web display and rounded.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

import geopandas as gpd
from shapely.geometry import mapping, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW_GEO = schema.RAW_DIR / "kosovo" / "geoboundaries_adm2" / "geoBoundaries-XKX-ADM2.geojson"
RAW_KAS = schema.RAW_DIR / "kosovo" / "kas_census2024"
NUTS_GEO = schema.BOUNDARIES_DIR / "NUTS2024.geojson"
BOUNDARY_VERSION = "XKMUN2017"
LEVEL = "municipality"
N_MUNI = 38
SIMPLIFY_DEG = 0.0005
COORD_DECIMALS = 5
MIN_OVERLAP = 0.80
MIN_COVER = 0.85
EQUAL_AREA = "EPSG:3035"
# geoBoundaries (OSM) name -> KAS Albanian name, only where folding is not enough.
ALIASES = {
    "Drenas": "Gllogoc",               # official name changed; KAS keeps "Gllogoc"
    "Pristina": "Prishtinë",           # English exonym in OSM
    "North Mitrovica": "Mitrovicë e Veriut",
    "Han i Elezit": "Hani i Elezit",
    "Zveçan": "Zveqan",                # two Albanian spellings (KAS uses "Zveqan")
}


def round_coords(obj, nd: int = COORD_DECIMALS):
    if isinstance(obj, float):
        return round(obj, nd)
    if isinstance(obj, (list, tuple)):
        return [round_coords(x, nd) for x in obj]
    return obj


def fold(name: str) -> str:
    """Lower-case ASCII key without diacritics and without a final -a/-e (Albanian definite/indefinite)."""
    s = unicodedata.normalize("NFKD", " ".join(name.split())).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[ae]$", "", s)


def kas_municipalities() -> list[tuple[str, str, str]]:
    """[(2-digit KAS code, Albanian label, English label)] for the 38 municipalities (KOSOVA row excluded)."""
    out = {}
    for lang in ("sq", "en"):
        js = json.loads((RAW_KAS / f"census2024_05.{lang}.json").read_text(encoding="utf-8-sig"))
        dim = next(d for d in js["id"] if len(js["dimension"][d]["category"]["index"]) == N_MUNI + 1)
        cat = js["dimension"][dim]["category"]
        for code, label in cat["label"].items():
            if cat["index"][code] == 0:
                if " ".join(label.split()) != "KOSOVA":
                    raise ValueError("first municipality item is not KOSOVA")
                continue
            out.setdefault(code, {})[lang] = " ".join(label.split())
    return sorted((f"{int(c):02d}", v["sq"], v["en"]) for c, v in out.items())


def match_names(osm_names: list[str], kas: list[tuple[str, str, str]]) -> dict[str, str]:
    """{OSM name: KAS code}; one-to-one over all municipalities or ValueError."""
    by_key = {fold(sq): code for code, sq, _ in kas}
    if len(by_key) != len(kas):
        raise ValueError("KAS names collide after folding")
    out = {}
    for n in osm_names:
        base = re.sub(r"^Municipality of\s+", "", " ".join(n.split()))
        key = fold(ALIASES.get(base, base))
        if key not in by_key:
            raise ValueError(f"no KAS municipality for geoBoundaries name {n!r}")
        out[n] = by_key[key]
    if sorted(out.values()) != sorted(by_key.values()):
        raise ValueError("municipality matching is not one-to-one")
    return out


def assign_nuts3(muni: gpd.GeoDataFrame, nuts: gpd.GeoDataFrame) -> dict[str, tuple[str, float]]:
    """{region_id: (NUTS3 code, overlap share)} by largest area overlap, with the coverage checks."""
    m = muni.to_crs(EQUAL_AREA)
    n = nuts.to_crs(EQUAL_AREA)
    out = {}
    for _, row in m.iterrows():
        area = row.geometry.area
        shares = {r.NUTS_ID: row.geometry.intersection(r.geometry).area / area for r in n.itertuples()}
        code, share = max(shares.items(), key=lambda kv: kv[1])
        if share < MIN_OVERLAP:
            raise ValueError(f"{row.region_id}: only {share:.0%} inside {code}")
        out[row.region_id] = (code, share)
    for r in n.itertuples():
        members = m[m["region_id"].map(lambda rid: out[rid][0]) == r.NUTS_ID]
        if members.empty:
            raise ValueError(f"{r.NUTS_ID}: no municipality assigned")
        cover = members.union_all().intersection(r.geometry).area / r.geometry.area
        if cover < MIN_COVER:
            raise ValueError(f"{r.NUTS_ID}: municipalities cover only {cover:.0%}")
    return out


def main() -> int:
    for p in (RAW_GEO, RAW_KAS / "census2024_05.sq.json", NUTS_GEO):
        if not p.is_file():
            print(f"Missing {p}; run the download scripts first")
            return 1
    raw = json.loads(RAW_GEO.read_text(encoding="utf-8"))
    if len(raw["features"]) != N_MUNI:
        raise ValueError(f"expected {N_MUNI} municipalities, got {len(raw['features'])}")
    kas = kas_municipalities()
    names = {code: (sq, en) for code, sq, en in kas}
    match = match_names([f["properties"]["shapeName"] for f in raw["features"]], kas)

    muni = gpd.GeoDataFrame(
        {"region_id": [f"XK_{match[f['properties']['shapeName']]}" for f in raw["features"]]},
        geometry=[shape(f["geometry"]) for f in raw["features"]], crs="EPSG:4326")
    nuts = gpd.read_file(NUTS_GEO)
    nuts = nuts[(nuts["region_id"].str.startswith("XK")) & (nuts["level"] == "NUTS3")] \
        if "region_id" in nuts.columns else nuts[(nuts["CNTR_CODE"] == "XK") & (nuts["LEVL_CODE"] == 3)]
    nuts = nuts.rename(columns={"region_id": "NUTS_ID"})[["NUTS_ID", "geometry"]]
    if len(nuts) != 7:
        raise ValueError(f"expected 7 Kosovo NUTS3 regions, got {len(nuts)}")
    nuts3 = assign_nuts3(muni, nuts)

    features, catalog = [], []
    for rid, geom in zip(muni["region_id"], muni.geometry):
        sq, en = names[rid[3:]]
        g = mapping(geom.simplify(SIMPLIFY_DEG, preserve_topology=True))
        features.append({
            "type": "Feature",
            "geometry": {"type": g["type"], "coordinates": round_coords(g["coordinates"])},
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": sq, "name_en": en if en != sq else "", "country": "XK",
                           "nuts3": nuts3[rid][0]},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, sq, en if en != sq else "", "XK"))

    features.sort(key=lambda f: f["properties"]["region_id"])
    geo_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({len(features)} features, {geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows(sorted(catalog, key=lambda r: r[2]))
    corr_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.nuts2024.csv"
    with corr_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["region_id", "nuts3", "overlap_share"])
        w.writerows((rid, c, f"{s:.3f}") for rid, (c, s) in sorted(nuts3.items()))
    print(f"Saved: {cat_path}, {corr_path}; min overlap {min(s for _, s in nuts3.values()):.1%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
