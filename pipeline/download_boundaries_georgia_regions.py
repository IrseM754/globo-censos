"""Download the boundaries of Georgia's first-level units (9 regions, the city of Tbilisi and the Autonomous
Republics of Adjara and Abkhazia, plus the "Provisional Administration" unit of the former South Ossetian
autonomous oblast) from the OCHA Common Operational Dataset of administrative boundaries (COD-AB, HDX dataset
`cod-ab-geo`), whose source is the National Statistics Office of Georgia (Geostat).

GISCO NUTS 2024 does not cover Georgia; this is the official Geostat geometry as republished by OCHA, preferred over
geoBoundaries (PROGRESS.md, Phase 0b R5: "official if it exists"). Licence CC BY-IGO (HDX record).

Saves, as-is, to data/raw/georgia/ocha_cod_ab/:
  cod-ab-geo.package.json     (HDX CKAN record: source, licence, dates, resources)
  geo_admin_boundaries.shp.zip (shapefiles of ADM0, ADM1, ADM2; EPSG:4326)
and a SOURCE.md (SHA-256 recorded). The zip (~10 MB) is kept out of git like the other raw geometries
(.gitignore); regenerate with this script.

Usage: python download_boundaries_georgia_regions.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://data.humdata.org/api/3/action/package_show?id=cod-ab-geo"
RESOURCE_NAME = "geo_admin_boundaries.shp.zip"
OUT_DIR = schema.RAW_DIR / "georgia" / "ocha_cod_ab"
META = OUT_DIR / "cod-ab-geo.package.json"
ZIP = OUT_DIR / RESOURCE_NAME
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Georgia regions — OCHA COD-AB (source: Geostat)

- **Publisher**: OCHA, Humanitarian Data Exchange, dataset "{title}" (`cod-ab-geo`, last modified {modified}).
- **Origin of the geometry**: {dataset_source} (HDX field `dataset_source`), administrative units valid
  from 2019-10-18 (field `valid_on`, version v01).
- **API record**: {api}
- **Download date**: {date}
- **Licence**: {license_title} as stated on HDX. Attribution "Geostat, via OCHA COD-AB" is required.
- **Why this source**: GISCO NUTS 2024 does not cover Georgia; this is Geostat's own geometry (PROGRESS.md Phase 0b
  R5: official geometry where it exists).
- **Units** (layer `geo_admin1`, 13): Tbilisi, the Autonomous Republics of Adjara and Abkhazia, 9 regions (mkhare)
  and the "Provisional Administration" (Georgian administrative unit for the former South Ossetian autonomous
  oblast). The 2014 census figures refer to the same regions (they are never redistributed, only drawn on this
  geometry). The census did not enumerate Abkhazia nor the Tskhinvali region: both are drawn as "no data".
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_georgia_regions.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_georgia_regions.py` -> `data/boundaries/GEADM2019.*`.
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=300)
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meta_raw = get(API)
    pkg = json.loads(meta_raw)["result"]
    res = [r for r in pkg["resources"] if r["name"] == RESOURCE_NAME]
    if len(res) != 1:
        raise ValueError(f"resource {RESOURCE_NAME} not found in the HDX record")
    zip_raw = get(res[0]["url"])
    lines = []
    for path, content, url in ((META, meta_raw, API), (ZIP, zip_raw, res[0]["url"])):
        path.write_bytes(content)
        sha = hashlib.sha256(content).hexdigest()
        lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
        print(path, len(content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(title=pkg["title"], modified=pkg.get("last_modified", "?"),
                         dataset_source=pkg.get("dataset_source", "?"), license_title=pkg.get("license_title", "?"),
                         api=API, date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
