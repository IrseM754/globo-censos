r"""Build the development GeoJSON used by the web UI while PMTiles are unavailable.

Joins the US geometry of a level with every ACS mode of that level from data/processed/
and writes web/public/dev/us_<level>.geojson (git-ignored; regenerate with this script).
Coordinates are rounded to 3 decimals (~100 m) to keep the county file small; this is
for development only, the real tiles come from build_tiles.py.

Usage:
  .venv\Scripts\python.exe pipeline/build_dev_geojson.py [state|county ...]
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


def _round(coords, nd=3):
    if isinstance(coords[0], (int, float)):
        return [round(c, nd) for c in coords]
    return [_round(c, nd) for c in coords]


def build_level(level: str) -> Path:
    frames = []
    for path in sorted((ROOT / "data" / "processed").glob("eeuu_acs5_*")):
        df = schema.coerce(schema.read_table(path))
        frames.append(df[df["level"] == level])
    data = pd.concat(frames, ignore_index=True)
    geometry = json.loads((ROOT / "data" / "boundaries" / f"CB2024_{level}.geojson").read_text(encoding="utf-8"))
    for f in geometry["features"]:
        f["geometry"]["coordinates"] = _round(f["geometry"]["coordinates"])
    gj = build_geojson(geometry, data)
    out = OUT_DIR / f"us_{level}.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(gj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{out} ({len(gj['features'])} features, {out.stat().st_size / 1e6:.1f} MB)")
    return out


def main(argv: list[str]) -> int:
    for level in argv or ["state", "county"]:
        build_level(level)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
