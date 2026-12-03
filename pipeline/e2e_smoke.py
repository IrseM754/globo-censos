"""End-to-end smoke test of the tile pipeline with one small country (Phase 1).

processed data (common format) -> validator -> GeoJSON join -> tippecanoe (Docker) -> PMTiles
-> tippecanoe-decode (Docker) -> every region and every mode payload is compared with the
processed data it came from.

Usage:
  .venv\\Scripts\\python.exe pipeline/e2e_smoke.py [--country SI] [--level NUTS3]
      [--data data/processed/slovenija_surs_census2002.parquet]
      [--geometry data/boundaries/NUTS2024.geojson] [--out tiles/e2e]

Defaults: Slovenia, census 2002 (SURS), 12 NUTS3 regions. Output (git-ignored):
tiles/e2e/<country>_<level>.geojson and .pmtiles. Exit code 0 = everything matched.
Requires Docker with the local `tippecanoe` image (see CLAUDE.md).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_tiles  # noqa: E402
import schema  # noqa: E402
import validate  # noqa: E402

SHARE_TOL = 1e-9


def header_zooms(pmtiles: Path) -> tuple[int, int]:
    """(min_zoom, max_zoom) from the PMTiles v3 header (bytes 100 and 101)."""
    head = pmtiles.read_bytes()[:127]
    if head[:7] != b"PMTiles" or head[7] != 3:
        raise ValueError(f"{pmtiles} is not a PMTiles v3 file")
    return head[100], head[101]


def decode_features(pmtiles: Path, zoom: int) -> list[dict]:
    """All features of one zoom level via tippecanoe-decode (Docker)."""
    work = pmtiles.parent.resolve()
    cmd = ["docker", "run", "--rm", "-v", f"{work}:/work", "tippecanoe", "tippecanoe-decode",
           "-z", str(zoom), "-Z", str(zoom), f"/work/{pmtiles.name}"]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8")
    doc = json.loads(out.stdout)
    feats: list[dict] = []
    for tile in doc.get("features", []):          # one FeatureCollection per tile
        for layer in tile.get("features", []):    # one FeatureCollection per layer
            feats.extend(layer.get("features", []))
    return feats


def compare(expected: dict[str, dict[str, dict]], feats: list[dict]) -> list[str]:
    """Differences between the expected mode payloads and the decoded tile features."""
    errors: list[str] = []
    seen: dict[str, dict] = {}
    for f in feats:
        p = f.get("properties") or {}
        rid = str(p.get("region_id"))
        seen.setdefault(rid, {}).update(p)
    missing = sorted(set(expected) - set(seen))
    if missing:
        errors.append(f"regions missing from the tiles: {missing}")
    extra = sorted(set(seen) - set(expected))
    if extra:
        errors.append(f"unexpected regions in the tiles: {extra}")
    for rid, modes in expected.items():
        props = seen.get(rid)
        if props is None:
            continue
        for key, payload in modes.items():
            raw = props.get(key)
            if raw is None:
                errors.append(f"{rid}: mode {key} missing")
                continue
            got = json.loads(raw)
            if got.get("year") != payload["year"] or got.get("source_id") != payload["source_id"]:
                errors.append(f"{rid}/{key}: year or source_id differ")
            exp_c, got_c = payload.get("cats", []), got.get("cats", [])
            if bool(got.get("nodata")) != bool(payload.get("nodata")) or len(exp_c) != len(got_c):
                errors.append(f"{rid}/{key}: breakdown size differs ({len(got_c)} vs {len(exp_c)})")
                continue
            for (c1, s1, v1), (c2, s2, v2) in zip(exp_c, got_c):
                if c1 != c2 or abs(s1 - s2) > SHARE_TOL or v1 != v2:
                    errors.append(f"{rid}/{key}: category {c1!r} differs ({c2!r}, {s2}, {v2})")
                    break
    return errors


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--country", default="SI")
    ap.add_argument("--level", default="NUTS3")
    ap.add_argument("--data", type=Path,
                    default=schema.PROCESSED_DIR / "slovenija_surs_census2002.parquet")
    ap.add_argument("--geometry", type=Path, default=schema.BOUNDARIES_DIR / "NUTS2024.geojson")
    ap.add_argument("--out", type=Path, default=schema.ROOT / "tiles" / "e2e")
    a = ap.parse_args(argv)

    df = schema.read_table(a.data)
    df = df[(df["level"] == a.level) & df["region_id"].astype(str).str.startswith(a.country)]
    if df.empty:
        print(f"no {a.level} rows for {a.country} in {a.data}")
        return 1
    # Coverage is checked against this country's part of the catalog only.
    catalog = {k: {r for r in v if r.startswith(a.country)}
               for k, v in validate.load_region_catalog().items()}
    errs = validate.validate(df, catalog)
    if errs:
        print("validator FAILED:", *errs, sep="\n  - ")
        return 1
    print(f"1/4 validator OK: {len(df)} rows, {df['region_id'].nunique()} regions, "
          f"modes {sorted(set(df['layer'] + '__' + df['variable']))}")

    geom = json.loads(a.geometry.read_text(encoding="utf-8"))
    geom["features"] = [f for f in geom["features"]
                        if f["properties"].get("level") == a.level
                        and str(f["properties"].get("region_id", "")).startswith(a.country)]
    gj = build_tiles.build_geojson(geom, df)
    a.out.mkdir(parents=True, exist_ok=True)
    stem = f"{a.country.lower()}_{a.level}"
    gj_path, pm_path = a.out / f"{stem}.geojson", a.out / f"{stem}.pmtiles"
    gj_path.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    print(f"2/4 GeoJSON: {gj_path} ({len(gj['features'])} features)")

    build_tiles.run_tippecanoe(gj_path, pm_path)
    print(f"3/4 PMTiles: {pm_path} ({pm_path.stat().st_size} bytes)")

    expected = build_tiles.mode_properties(df)
    failed = False
    zmin, zmax = header_zooms(pm_path)
    print(f"    zoom range in the header: {zmin}-{zmax}")
    for z in sorted({zmin, (zmin + zmax) // 2, zmax}):
        feats = decode_features(pm_path, z)
        diffs = compare(expected, feats)
        status = "OK" if not diffs else "FAILED"
        print(f"4/4 decode z{z}: {len(feats)} feature parts, {status}")
        for d in diffs[:20]:
            print("  -", d)
        failed |= bool(diffs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
