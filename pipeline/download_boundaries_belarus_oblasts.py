"""Download the boundaries of Belarus's 6 oblasts and Minsk city from geoBoundaries (gbOpen, BLR ADM1).

Belstat publishes no downloadable boundary files (and its site cannot be reached from this machine), and
GISCO NUTS does not cover Belarus, so the open geoBoundaries release is used, as foreseen for the countries
without NUTS/LAU geometry (PROGRESS.md, Phase 0b R5: "official if it exists; otherwise geoBoundaries, citing
its origin"). geoBoundaries builds this layer from CIESIN (Gridded Population of the World v3 boundaries).

Saves, as-is, to data/raw/belarus/geoboundaries_adm1/:
  geoBoundaries-BLR-ADM1.meta.json   (geoBoundaries API record: source, licence, build date, unit count)
  geoBoundaries-BLR-ADM1.geojson     (full-resolution boundaries, EPSG:4326, ~0.5 MB)
and a SOURCE.md (SHA-256 recorded). The GeoJSON is small but kept out of git like the other raw geometries
(.gitignore); regenerate with this script.

Usage: python download_boundaries_belarus_oblasts.py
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

API = "https://www.geoboundaries.org/api/current/gbOpen/BLR/ADM1/"
OUT_DIR = schema.RAW_DIR / "belarus" / "geoboundaries_adm1"
META = OUT_DIR / "geoBoundaries-BLR-ADM1.meta.json"
GEO = OUT_DIR / "geoBoundaries-BLR-ADM1.geojson"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Belarus oblasts and Minsk city — geoBoundaries gbOpen BLR ADM1

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `{boundaryID}`
  ("{boundaryCanonical}", {admUnitCount} units, year represented {boundaryYearRepresented}, built {buildDate}).
- **Origin of the geometry**: {boundarySource} ({boundarySourceURL}); source data update {sourceDataUpdateDate}.
- **API record**: {api}
- **Geometry file**: {gj}
- **Download date**: {date}
- **Licence**: {boundaryLicense} as stated by geoBoundaries (licence source: {licenseSource}). Attribution
  "geoBoundaries (CIESIN)" is required.
- **Why this source**: GISCO NUTS does not cover Belarus and Belstat publishes no downloadable boundaries (its site
  resets every connection from the machine running the pipeline); PROGRESS.md Phase 0b R5 allows geoBoundaries,
  citing its origin, where there is no official geometry.
- **Caveat**: the boundaries represent {boundaryYearRepresented}; the 2019 census figures refer to the oblasts and
  Minsk city as they were on 4 October 2019 (Minsk city has absorbed some surrounding land since then; the
  figures are never redistributed, only drawn on this geometry).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_belarus_oblasts.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_belarus_oblasts.py` -> `data/boundaries/BYOBL2005.*`
  (region_id = ISO 3166-2 code in geoBoundaries `shapeISO`).
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=300)
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meta_raw = get(API)
    meta = json.loads(meta_raw)
    geo_raw = get(meta["gjDownloadURL"])
    if len(json.loads(geo_raw)["features"]) != int(meta["admUnitCount"]):
        raise ValueError("feature count differs from the API record")
    lines = []
    for path, content, url in ((META, meta_raw, API), (GEO, geo_raw, meta["gjDownloadURL"])):
        path.write_bytes(content)
        sha = hashlib.sha256(content).hexdigest()
        lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
        print(path, len(content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API, gj=meta["gjDownloadURL"], date=dt.date.today().isoformat(),
                         files="\n".join(lines), **meta),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
