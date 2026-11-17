"""Fronteras NUTS de GISCO (raw) -> geometria + catalogo de regiones (data/boundaries/).

Uso:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_gisco.py

Lee:   data/raw/europa/gisco/NUTS_RG_20M_2024_4326.geojson
Escribe:
  data/boundaries/NUTS2024.geojson        (region_id, level, name -> para build_tiles.py)
  data/boundaries/NUTS2024.regions.csv    (boundary_version, level, region_id -> para validate.py)
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "europa" / "gisco" / "NUTS_RG_20M_2024_4326.geojson"
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
BOUNDARY_VERSION = "NUTS2024"
LEVEL_BY_CODE = {0: "NUTS0", 1: "NUTS1", 2: "NUTS2", 3: "NUTS3"}


def main() -> int:
    if not RAW_PATH.is_file():
        print(f"Falta {RAW_PATH}; ejecuta antes pipeline/download_boundaries_gisco.py")
        return 1

    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    out_features = []
    catalog_rows = []
    for f in raw["features"]:
        p = f["properties"]
        level = LEVEL_BY_CODE.get(p["LEVL_CODE"])
        if level is None:
            continue
        region_id = p["NUTS_ID"]
        out_features.append({
            "type": "Feature",
            "geometry": f["geometry"],
            "properties": {
                "region_id": region_id,
                "level": level,
                "boundary_version": BOUNDARY_VERSION,
                "name": p.get("NAME_LATN"),
                "country": p.get("CNTR_CODE"),
            },
        })
        catalog_rows.append((BOUNDARY_VERSION, level, region_id))

    BOUNDARIES_DIR.mkdir(parents=True, exist_ok=True)
    geo_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": out_features}, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Guardado: {geo_path} ({len(out_features)} features)")

    csv_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id"])
        w.writerows(catalog_rows)
    print(f"Guardado: {csv_path} ({len(catalog_rows)} filas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
