r"""Development GeoJSON -> vector tiles (PMTiles) + region properties, for a fast map (R6 performance).

Reads   web/public/dev/<file>.geojson   (pipeline/build_dev_geojson.py)
Writes  web/public/dev/<file>.pmtiles     geometry only; feature id = index of the feature in the GeoJSON
        web/public/dev/<file>.props.json  everything else, without geometry: version info, mode list and the
                                          properties of every feature (columnar), same index as the tile ids

The web draws the geometry from the tiles (only the tiles in view are fetched, already simplified per zoom by
tippecanoe) and paints each feature through MapLibre feature-state, so a mode switch never re-sends or re-tiles
geometry. The breakdowns stay in web/public/dev/<file>/<mode>.json as before.

Tiles: tippecanoe in the local Docker image (CLAUDE.md). --detect-shared-borders simplifies every border shared by
two regions once, so no gaps open between neighbours; no feature is dropped to fit a tile size (a choropleth needs
every region), only sub-pixel polygons are merged by tippecanoe's tiny-polygon reduction at low zoom.

Usage:
  .venv\Scripts\python.exe pipeline/build_dev_tiles.py [file stem ...]   (default: every level GeoJSON)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "web" / "public" / "dev"
SKIP = {"world_admin0", "us_states"}
MAX_ZOOM = 10
TIPPECANOE_OPTIONS = ["-Z0", f"-z{MAX_ZOOM}", "--force", "--detect-shared-borders", "--no-tile-size-limit",
                      "--no-feature-limit", "--simplification=2", "--low-detail=10", "-l", "regions"]


def columnar(props: list[dict]) -> dict:
    """{"columns": [...], "rows": [[...], ...]}: one list per feature, None where a property is absent."""
    cols: list[str] = []
    for p in props:
        for k in p:
            if k not in cols:
                cols.append(k)
    return {"columns": cols, "rows": [[p.get(c) for c in cols] for p in props]}


def write_props(gj: dict, out: Path) -> None:
    meta = {k: v for k, v in gj.items() if k not in ("type", "features")}
    meta["count"] = len(gj["features"])
    meta["properties"] = columnar([f.get("properties") or {} for f in gj["features"]])
    out.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def run_tippecanoe(gj: dict, out: Path) -> None:
    """GeoJSON in through stdin, PMTiles out through stdout: the container works on its own disk (a bind mount
    of a Windows folder makes tippecanoe's many small writes very slow)."""
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        raise RuntimeError("Docker is not running (docker info fails); start Docker Desktop")
    feats = [{"type": "Feature", "id": i, "geometry": f["geometry"], "properties": {}}
             for i, f in enumerate(gj["features"])]
    data = json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")).encode()
    script = ("cat > /tmp/in.geojson && tippecanoe -q -o /tmp/out.pmtiles " + " ".join(TIPPECANOE_OPTIONS)
              + " /tmp/in.geojson && cat /tmp/out.pmtiles")
    r = subprocess.run(["docker", "run", "--rm", "-i", "tippecanoe", "sh", "-c", script], input=data,
                       capture_output=True)
    if r.returncode != 0 or not r.stdout.startswith(b"PMTiles"):
        raise RuntimeError(f"tippecanoe failed: {r.stderr.decode(errors='replace')[-2000:]}")
    out.write_bytes(r.stdout)


def build(stem: str) -> None:
    gj = json.loads((DEV / f"{stem}.geojson").read_text(encoding="utf-8"))
    write_props(gj, DEV / f"{stem}.props.json")
    run_tippecanoe(gj, DEV / f"{stem}.pmtiles")
    print(f"{stem}: {len(gj['features'])} features, tiles {(DEV / f'{stem}.pmtiles').stat().st_size / 1e6:.1f} MB, "
          f"props {(DEV / f'{stem}.props.json').stat().st_size / 1e6:.1f} MB")


def main(argv: list[str]) -> int:
    stems = argv or sorted(p.stem for p in DEV.glob("*.geojson") if p.stem not in SKIP)
    for stem in stems:
        build(stem)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
