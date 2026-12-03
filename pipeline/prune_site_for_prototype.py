"""Prepare a built site (web/dist) for publication as a public prototype.

Run after ``npm --prefix web run build`` with ``VITE_BASE`` set (see docs/deploy.md):

    .venv/Scripts/python.exe pipeline/prune_site_for_prototype.py web/dist

It only edits the copy under ``<dist>/dev``; ``web/public/dev`` and ``data/processed`` are never touched.

1. Deletes the files the app never requests: the per-level GeoJSON (the map draws the ``.pmtiles``) and
   test folders (config/prototype_site.yaml, ``keep_geojson`` / ``drop_dirs``).
2. Blanks every breakdown whose source is excluded from the prototype (``excluded_source_prefixes``): the row
   becomes ``null``, which the app reads as "no data" for that region and mode. Nothing is estimated or
   replaced by another source.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[1] / "config" / "prototype_site.yaml"


def load_config(path: Path = CONFIG) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def blank_excluded(encoded: dict, prefixes: tuple[str, ...]) -> int:
    """Set to None the rows of an encoded mode file whose source is excluded; return how many."""
    sources = encoded.get("sources") or []
    excluded = {i for i, s in enumerate(sources) if s.startswith(prefixes)}
    if not excluded:
        return 0
    n = 0
    rows = encoded.get("rows") or []
    for k, row in enumerate(rows):
        if row and row[1] in excluded:
            rows[k] = None
            n += 1
    # The source names stay in the list (row indexes point into it) but no row refers to them any more.
    return n


def prune(dist: Path, cfg: dict) -> dict:
    dev = dist / "dev"
    if not dev.is_dir():
        raise SystemExit(f"{dev} not found: build the site first (npm --prefix web run build)")
    keep = set(cfg.get("keep_geojson") or [])
    prefixes = tuple(cfg.get("excluded_source_prefixes") or [])
    stats = {"geojson_removed": 0, "dirs_removed": 0, "rows_blanked": 0, "files_changed": 0}
    for name in cfg.get("drop_dirs") or []:
        if (dev / name).is_dir():
            shutil.rmtree(dev / name)
            stats["dirs_removed"] += 1
    for p in dev.glob("*.geojson"):
        if p.name not in keep:
            p.unlink()
            stats["geojson_removed"] += 1
    for p in sorted(dev.glob("*/*.json")):
        encoded = json.loads(p.read_text(encoding="utf-8"))
        n = blank_excluded(encoded, prefixes)
        if n:
            p.write_text(json.dumps(encoded, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            stats["rows_blanked"] += n
            stats["files_changed"] += 1
    return stats


def remaining_excluded(dist: Path, cfg: dict) -> int:
    """Rows that still point to an excluded source (must be 0 after prune)."""
    prefixes = tuple(cfg.get("excluded_source_prefixes") or [])
    n = 0
    for p in (dist / "dev").glob("*/*.json"):
        encoded = json.loads(p.read_text(encoding="utf-8"))
        sources = encoded.get("sources") or []
        n += sum(1 for row in encoded.get("rows") or [] if row and sources[row[1]].startswith(prefixes))
    return n


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    dist = Path(argv[1]).resolve()
    cfg = load_config()
    stats = prune(dist, cfg)
    left = remaining_excluded(dist, cfg)
    size = sum(f.stat().st_size for f in dist.rglob("*") if f.is_file())
    print(f"{stats} | rows still excluded: {left} | site size: {size / 1e6:.1f} MB")
    return 1 if left else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
