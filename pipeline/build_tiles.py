"""Geometry + data (common format) -> GeoJSON -> PMTiles (tippecanoe in Docker).

Usage:
  .venv\\Scripts\\python.exe pipeline/build_tiles.py GEOMETRY.geojson DATA.csv OUTPUT.pmtiles [--geojson-only]

For each mode (layer, variable) the feature gets the property "<layer>__<variable>"
holding JSON {"year":..,"source_id":..,"cats":[[category, share, value], ...]} sorted
by descending share, with the COMPLETE breakdown exactly as the census publishes it.
If the region has no data for a mode, the property is absent or has "nodata": true
(the frontend draws it as grey hatching). Never estimated.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402


def mode_key(layer: str, variable: str) -> str:
    return f"{layer}__{variable}"


def _payload(g: pd.DataFrame) -> dict:
    """Payload of one (region, mode, year): the complete breakdown sorted by share, or "no data"."""
    sid, year = str(g["source_id"].iloc[0]), int(g["year"].iloc[0])
    if (g["category"] == schema.NO_DATA_CATEGORY).any():
        return {"year": year, "source_id": sid, "nodata": True}
    g = g.sort_values("share", ascending=False)
    # A share published without a count (survey estimates, APS) keeps value None.
    cats = [[c, float(s), None if pd.isna(v) else float(v)] for c, s, v in
            zip(g["category"], g["share"], g["value"])]
    return {"year": year, "source_id": sid, "cats": cats}


def mode_properties(df: pd.DataFrame) -> dict[str, dict[str, dict]]:
    """{region_id: {mode_key: payload}}: the latest year with data per (region, mode), else the latest "no data".

    Older years with data go, newest first, to the payload's "history" list (the web timeline, QUESTIONS.md Q84);
    each keeps its own year and source, nothing is carried over from one year to another.
    """
    out: dict[str, dict[str, dict]] = {}
    df = schema.coerce(df)
    for (rid, layer, var), g in df.groupby(["region_id", "layer", "variable"]):
        years = [_payload(y) for _, y in sorted(g.groupby("year"), key=lambda kv: -int(kv[0]))]
        with_data = [p for p in years if not p.get("nodata")]
        payload = dict(with_data[0]) if with_data else years[0]
        if len(with_data) > 1:
            payload["history"] = with_data[1:]
        out.setdefault(str(rid), {})[mode_key(layer, var)] = payload
    return out


def build_geojson(geometry: dict, df: pd.DataFrame, id_field: str = "region_id") -> dict:
    props = mode_properties(df)
    feats = []
    for f in geometry["features"]:
        p = dict(f.get("properties") or {})
        rid = str(p.get(id_field))
        for k, payload in props.get(rid, {}).items():
            p[k] = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        feats.append({"type": "Feature", "geometry": f["geometry"], "properties": p})
    return {"type": "FeatureCollection", "features": feats}


# tippecanoe options. --detect-shared-borders simplifies each border shared by two regions
# once, identically for both, at every zoom level, so no slivers open between neighbours (R3).
TIPPECANOE_OPTIONS = ["-zg", "--force", "--detect-shared-borders",
                      "--drop-densest-as-needed", "--coalesce-densest-as-needed"]


def run_tippecanoe(geojson: Path, out: Path, layer_name: str = "regions") -> None:
    """Run tippecanoe through the `tippecanoe` Docker image (see CLAUDE.md)."""
    probe = subprocess.run(["docker", "info"], capture_output=True)
    if probe.returncode != 0:
        raise RuntimeError("Docker is not available (docker info fails); see PROGRESS.md Phase 0")
    work = geojson.parent.resolve()
    cmd = ["docker", "run", "--rm", "-v", f"{work}:/work", "tippecanoe", "tippecanoe",
           "-o", f"/work/{out.name}", "-l", layer_name, *TIPPECANOE_OPTIONS,
           f"/work/{geojson.name}"]
    subprocess.run(cmd, check=True)
    if out.parent.resolve() != work:
        (work / out.name).replace(out)


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 3:
        print(__doc__)
        return 2
    geom_path, data_path, out_path = map(Path, args)
    geometry = json.loads(geom_path.read_text(encoding="utf-8"))
    gj = build_geojson(geometry, schema.read_table(data_path))
    gj_path = out_path.with_suffix(".geojson")
    gj_path.parent.mkdir(parents=True, exist_ok=True)
    gj_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"GeoJSON: {gj_path} ({len(gj['features'])} features)")
    if "--geojson-only" not in argv:
        run_tippecanoe(gj_path, out_path)
        print(f"PMTiles: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
