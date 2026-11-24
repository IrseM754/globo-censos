"""Download the boundaries of Greenland's municipalities (Kommune Kujalleq, Kommuneqarfik Sermersooq, Qeqqata
Kommunia, Kommune Qeqertalik, Avannaata Kommunia) and the Northeast Greenland National Park from geoBoundaries
(gbOpen, GRL ADM1).

GISCO does not cover Greenland (not in NUTS/LAU) and Statistics Greenland publishes no downloadable boundary files,
so the open geoBoundaries release is used, as for the other countries without NUTS/LAU geometry (PROGRESS.md,
Phase 0b R5: "official if it exists; otherwise geoBoundaries, citing its origin"). geoBoundaries takes this layer
from Wikipedia maps (CC BY-SA 3.0).

Saves, as-is, to data/raw/greenland/geoboundaries_adm1/:
  geoBoundaries-GRL-ADM1.meta.json   (geoBoundaries API record: source, licence, build date, unit count)
  geoBoundaries-GRL-ADM1.geojson     (full-resolution boundaries, EPSG:4326)
and a SOURCE.md (SHA-256 recorded). The GeoJSON is kept out of git like the other raw geometries
(.gitignore); regenerate with this script.

Usage: python download_boundaries_greenland_municipalities.py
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

API = "https://www.geoboundaries.org/api/current/gbOpen/GRL/ADM1/"
OUT_DIR = schema.RAW_DIR / "greenland" / "geoboundaries_adm1"
META = OUT_DIR / "geoBoundaries-GRL-ADM1.meta.json"
GEO = OUT_DIR / "geoBoundaries-GRL-ADM1.geojson"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Greenland municipalities and National Park — geoBoundaries gbOpen GRL ADM1

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `{boundaryID}`
  ({admUnitCount} units, year represented {boundaryYearRepresented}, built {buildDate}).
- **Origin of the geometry**: {boundarySource} ({boundarySourceURL}); source data update {sourceDataUpdateDate}.
- **API record**: {api}
- **Geometry file**: {gj}
- **Download date**: {date}
- **Licence**: {boundaryLicense} as stated by geoBoundaries ({licenseDetail}; licence source: {licenseSource}).
  Attribution "geoBoundaries (Wikipedia)" is required; derived geometry is shared under the same licence.
- **Why this source**: GISCO does not cover Greenland and Statistics Greenland publishes no downloadable boundaries;
  PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its origin, where there is no official geometry.
- **Caveat**: the boundaries represent {boundaryYearRepresented} (the five municipalities in force since 2018 and the
  National Park). Statistics Greenland's "Outside municipalities" (National Park and Pituffik) is drawn on the
  National Park polygon; Pituffik, an enclave inside Avannaata, is not a separate polygon here (QUESTIONS.md Q37).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_greenland_municipalities.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_greenland_municipalities.py` -> `data/boundaries/GLMUN2018.*`.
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
