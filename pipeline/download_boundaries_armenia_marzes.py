"""Download the boundaries of Armenia's first-level units (the 10 marzes and the city of Yerevan) from the OCHA
Common Operational Dataset of administrative boundaries (COD-AB, HDX dataset `cod-ab-arm`), whose source is the
Government of Armenia.

GISCO NUTS 2024 does not cover Armenia; this is the official geometry as republished by OCHA, preferred over
geoBoundaries (PROGRESS.md, Phase 0b R5: "official if it exists"), as for Georgia. Licence CC BY-IGO (HDX record).

Saves, as-is, to data/raw/armenia/ocha_cod_ab/:
  cod-ab-arm.package.json      (HDX CKAN record: source, licence, dates, resources)
  arm_admin_boundaries.shp.zip (shapefiles of ADM0, ADM1, ADM2; EPSG:4326)
and a SOURCE.md (SHA-256 recorded). The zip is kept out of git like the other raw geometries (.gitignore);
regenerate with this script.

Usage: python download_boundaries_armenia_marzes.py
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

API = "https://data.humdata.org/api/3/action/package_show?id=cod-ab-arm"
RESOURCE_NAME = "arm_admin_boundaries.shp.zip"
OUT_DIR = schema.RAW_DIR / "armenia" / "ocha_cod_ab"
META = OUT_DIR / "cod-ab-arm.package.json"
ZIP = OUT_DIR / RESOURCE_NAME
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Armenia marzes — OCHA COD-AB (source: Government of Armenia)

- **Publisher**: OCHA, Humanitarian Data Exchange, dataset "{title}" (`cod-ab-arm`, last modified {modified}).
- **Origin of the geometry**: {dataset_source} (HDX field `dataset_source`); layer `arm_admin1`, units valid from
  2023-10-02 (field `valid_on`, version v01).
- **API record**: {api}
- **Download date**: {date}
- **Licence**: {license_title} as stated on HDX. Attribution "Government of Armenia, via OCHA COD-AB" is required.
- **Why this source**: GISCO NUTS 2024 does not cover Armenia; official geometry where it exists (PROGRESS.md
  Phase 0b R5).
- **Units** (layer `arm_admin1`, 11): the city of Yerevan and the 10 marzes, the same units as the marz tables of
  the 2022 census (figures are never redistributed, only drawn on this geometry).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_armenia_marzes.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_armenia_marzes.py` -> `data/boundaries/AMADM2023.*`.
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
