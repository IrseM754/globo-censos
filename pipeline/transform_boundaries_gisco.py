"""GISCO NUTS boundaries (raw) -> geometry + region catalog (data/boundaries/).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_gisco.py

Reads:  data/raw/europa/gisco/NUTS_RG_20M_2024_4326.geojson
Writes:
  data/boundaries/NUTS2024.geojson        (region_id, level, name -> for build_tiles.py)
  data/boundaries/NUTS2024.regions.csv    (boundary_version, level, region_id -> for validate.py)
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


LABELS_PATH = ROOT / "data" / "raw" / "wikidata" / "nuts_labels" / "nuts_labels_en.json"


def load_english_labels() -> dict[str, str]:
    """{NUTS code: English label} from the Wikidata download (empty if missing)."""
    if not LABELS_PATH.is_file():
        print(f"Warning: {LABELS_PATH} missing; name_en left empty")
        return {}
    labels: dict[str, str] = {}
    for b in json.loads(LABELS_PATH.read_text(encoding="utf-8"))["results"]["bindings"]:
        labels.setdefault(b["code"]["value"], b["label"]["value"])
    return labels


def main() -> int:
    if not RAW_PATH.is_file():
        print(f"Missing {RAW_PATH}; run pipeline/download_boundaries_gisco.py first")
        return 1

    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    labels = load_english_labels()
    out_features = []
    catalog_rows = []
    for f in raw["features"]:
        p = f["properties"]
        level = LEVEL_BY_CODE.get(p["LEVL_CODE"])
        if level is None:
            continue
        region_id = p["NUTS_ID"]
        name = p.get("NUTS_NAME") or p.get("NAME_LATN")
        en = labels.get(region_id, "")
        name_en = en if en and en != name else ""  # only when it differs from the official name
        out_features.append({
            "type": "Feature",
            "geometry": f["geometry"],
            "properties": {
                "region_id": region_id,
                "level": level,
                "boundary_version": BOUNDARY_VERSION,
                "name": name,
                "name_en": name_en,
                "country": p.get("CNTR_CODE"),
            },
        })
        catalog_rows.append((BOUNDARY_VERSION, level, region_id, name, name_en))

    BOUNDARIES_DIR.mkdir(parents=True, exist_ok=True)
    geo_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": out_features}, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Saved: {geo_path} ({len(out_features)} features)")

    csv_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en"])
        w.writerows(catalog_rows)
    print(f"Saved: {csv_path} ({len(catalog_rows)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
