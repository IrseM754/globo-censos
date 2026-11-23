"""Download the boundaries of Ukraine's first-level units (24 oblasts, the Autonomous Republic of Crimea, Kyiv
city and Sevastopol city) from geoBoundaries (gbOpen, UKR ADM1).

GISCO NUTS 2024 includes Ukraine only as a whole country (NUTS 0, no NUTS 2/3), and Ukrstat publishes no
downloadable boundary files with the 2001 census, so the open geoBoundaries release is used, as foreseen for the
countries without NUTS/LAU geometry (PROGRESS.md, Phase 0b R5: "official if it exists; otherwise geoBoundaries,
citing its origin"), as for Belarus. geoBoundaries builds this layer from OpenStreetMap (Wambacher's boundary
extracts), licence ODbL 1.0.

Saves, as-is, to data/raw/ukraine/geoboundaries_adm1/:
  geoBoundaries-UKR-ADM1.meta.json   (geoBoundaries API record: source, licence, build date, unit count)
  geoBoundaries-UKR-ADM1.geojson     (full-resolution boundaries, EPSG:4326)
and a SOURCE.md (SHA-256 recorded). The GeoJSON is kept out of git like the other raw geometries
(.gitignore); regenerate with this script.

Usage: python download_boundaries_ukraine_oblasts.py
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

API = "https://www.geoboundaries.org/api/current/gbOpen/UKR/ADM1/"
OUT_DIR = schema.RAW_DIR / "ukraine" / "geoboundaries_adm1"
META = OUT_DIR / "geoBoundaries-UKR-ADM1.meta.json"
GEO = OUT_DIR / "geoBoundaries-UKR-ADM1.geojson"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Ukraine oblasts, Crimea, Kyiv and Sevastopol — geoBoundaries gbOpen UKR ADM1

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `{boundaryID}`
  ({admUnitCount} units, year represented {boundaryYearRepresented}, built {buildDate}).
- **Origin of the geometry**: {boundarySource} ({boundarySourceURL}); source data update {sourceDataUpdateDate}.
- **API record**: {api}
- **Geometry file**: {gj}
- **Download date**: {date}
- **Licence**: {boundaryLicense} as stated by geoBoundaries (licence source: {licenseSource}). Attribution
  "geoBoundaries (OpenStreetMap contributors)" is required.
- **Why this source**: GISCO NUTS 2024 has Ukraine only as NUTS 0 and Ukrstat publishes no downloadable
  boundaries; PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its origin, where there is no official geometry.
- **Caveat**: the boundaries represent {boundaryYearRepresented}; the 2001 census figures refer to the
  first-level units as they were on 5 December 2001 (the oblast borders did not change in between; the figures are
  never redistributed, only drawn on this geometry).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_ukraine_oblasts.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_ukraine_oblasts.py` -> `data/boundaries/UAOBL2017.*`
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
