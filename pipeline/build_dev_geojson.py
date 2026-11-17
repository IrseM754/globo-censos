r"""Build the development GeoJSON used by the web UI while PMTiles are unavailable.

Joins the geometry of an area's level (US counties/states, Europe NUTS0/2/3) with every
mode of that level from data/processed/ and writes web/public/dev/<area>_<level>.geojson
(git-ignored; regenerate with this script).
Coordinates are rounded to 3 decimals (~100 m) to keep the county file small; this is
for development only, the real tiles come from build_tiles.py.

Usage:
  .venv\Scripts\python.exe pipeline/build_dev_geojson.py [us_state us_county europe_NUTS0 europe_NUTS2 europe_NUTS3 ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from build_tiles import build_geojson  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "web" / "public" / "dev"

# area -> (glob of processed files, level -> geometry file)
AREAS = {
    "us": ("eeuu_acs5_*", {"state": "CB2024_state.geojson", "county": "CB2024_county.geojson"}),
    "europe": (
        "europa_eurostat_*",
        {"NUTS0": "NUTS2024.geojson", "NUTS2": "NUTS2024.geojson", "NUTS3": "NUTS2024.geojson"},
    ),
}


def _round(coords, nd=3):
    if isinstance(coords[0], (int, float)):
        return [round(c, nd) for c in coords]
    return [_round(c, nd) for c in coords]


def build_level(area: str, level: str) -> Path:
    pattern, geoms = AREAS[area]
    frames = []
    for path in sorted((ROOT / "data" / "processed").glob(pattern)):
        df = schema.coerce(schema.read_table(path))
        frames.append(df[df["level"] == level])
    data = pd.concat(frames, ignore_index=True)
    geometry = json.loads((ROOT / "data" / "boundaries" / geoms[level]).read_text(encoding="utf-8"))
    # Single-file geometries (NUTS) hold every level: keep only this one.
    geometry["features"] = [f for f in geometry["features"] if f["properties"].get("level", level) == level]
    for f in geometry["features"]:
        f["geometry"]["coordinates"] = _round(f["geometry"]["coordinates"])
    gj = build_geojson(geometry, data)
    out = OUT_DIR / f"{area}_{level}.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(gj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{out} ({len(gj['features'])} features, {out.stat().st_size / 1e6:.1f} MB)")
    return out


def main(argv: list[str]) -> int:
    targets = argv or [f"{a}_{lvl}" for a, (_, geoms) in AREAS.items() for lvl in geoms]
    for target in targets:
        area, level = target.split("_", 1)
        build_level(area, level)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
