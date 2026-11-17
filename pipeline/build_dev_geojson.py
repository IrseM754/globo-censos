"""Build the development GeoJSON used by the web UI while PMTiles are unavailable.

Joins the US state geometry with every state-level ACS mode from data/processed/ and
writes web/public/dev/us_states.geojson (git-ignored; regenerate with this script).

Usage:
  .venv\\Scripts\\python.exe pipeline/build_dev_geojson.py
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
GEOMETRY = ROOT / "data" / "boundaries" / "CB2024_state.geojson"
OUT = ROOT / "web" / "public" / "dev" / "us_states.geojson"


def main() -> int:
    frames = []
    for path in sorted((ROOT / "data" / "processed").glob("eeuu_acs5_*")):
        df = schema.coerce(schema.read_table(path))
        frames.append(df[df["level"] == "state"])
    data = pd.concat(frames, ignore_index=True)
    geometry = json.loads(GEOMETRY.read_text(encoding="utf-8"))
    gj = build_geojson(geometry, data)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"{OUT} ({len(gj['features'])} features, {OUT.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
