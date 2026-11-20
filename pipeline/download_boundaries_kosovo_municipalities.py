"""Download the boundaries of Kosovo's 38 municipalities from geoBoundaries (gbOpen, XKX ADM2).

GISCO publishes no LAU geometry for Kosovo, and the Kosovo Cadastral Agency's geoportal
(geoportal.rks-gov.net) is a JavaScript application with no public WFS/WMS endpoint, so the open
geoBoundaries release is used, as accepted in QUESTIONS.md Q18 (option A: "geoBoundaries/OCHA HDX citing
their origin"). geoBoundaries builds this layer from OpenStreetMap (Wambacher's OSM boundaries extract).

Saves, as-is, to data/raw/kosovo/geoboundaries_adm2/:
  geoBoundaries-XKX-ADM2.meta.json   (geoBoundaries API record: source, licence, build date, unit count)
  geoBoundaries-XKX-ADM2.geojson     (full-resolution boundaries, EPSG:4326)
and a SOURCE.md (SHA-256 recorded). ~3 MB -> not versioned (.gitignore); regenerate with this script.

Usage: python download_boundaries_kosovo_municipalities.py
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

API = "https://www.geoboundaries.org/api/current/gbOpen/XKX/ADM2/"
OUT_DIR = schema.RAW_DIR / "kosovo" / "geoboundaries_adm2"
META = OUT_DIR / "geoBoundaries-XKX-ADM2.meta.json"
GEO = OUT_DIR / "geoBoundaries-XKX-ADM2.geojson"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Kosovo municipalities — geoBoundaries gbOpen XKX ADM2

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `{boundaryID}`
  ("{boundaryCanonical}", {admUnitCount} units, year represented {boundaryYearRepresented}, built {buildDate}).
- **Origin of the geometry**: {boundarySource} ({boundarySourceURL}); source data update {sourceDataUpdateDate}.
- **API record**: {api}
- **Geometry file**: {gj}
- **Download date**: {date}
- **Licence**: {boundaryLicense} as stated by geoBoundaries (licence source: {licenseSource}). The geometry is derived
  from OpenStreetMap: attribution "© OpenStreetMap contributors, via geoBoundaries" is required and derived
  geometry is shared under the same terms.
- **Why this source**: GISCO publishes no LAU geometry for Kosovo and the Kosovo Cadastral Agency geoportal
  (geoportal.rks-gov.net) offers no public download/WFS endpoint; QUESTIONS.md Q18 (answered 2026-11-20) accepts
  geoBoundaries citing its origin.
- **Files** (not versioned, ~3 MB; regenerate with `pipeline/download_boundaries_kosovo_municipalities.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_kosovo_municipalities.py` -> `data/boundaries/XKMUN2017.*`
  (names matched to the 38 municipalities of the KAS census 2024 tables; NUTS3 assigned by area overlap with
  GISCO NUTS 2024).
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
