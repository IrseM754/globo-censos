"""Download the boundaries of the federal subjects of Russia from geoBoundaries (gbOpen, RUS ADM1), and the
Natural Earth "geography regions" polygons (1:10m), whose "URAL MOUNTAINS" polygon decides which subjects east of
European Russia are included (R5: Russia up to the Urals, including whole the subjects that touch the Urals).

GISCO NUTS does not cover Russia and Rosstat publishes no downloadable boundary files (its servers reset every
connection from this machine, 2026-11-23), so the open geoBoundaries release is used, as foreseen for the
countries without NUTS/LAU geometry (PROGRESS.md, Phase 0b R5), as for Belarus and Ukraine. geoBoundaries builds
this layer from OpenStreetMap (Wambacher's boundary extracts), licence ODbL 1.0; it has 83 subjects (without
Crimea and Sevastopol, which are drawn with Ukraine's census).

Saves, as-is, to data/raw/russia/geoboundaries_adm1/:
  geoBoundaries-RUS-ADM1.meta.json   (geoBoundaries API record: source, licence, build date, unit count)
  geoBoundaries-RUS-ADM1.geojson     (full-resolution boundaries, EPSG:4326, ~60 MB)
  ne_10m_geography_regions_polys.zip (Natural Earth, public domain)
and a SOURCE.md (SHA-256 recorded). The files are kept out of git (.gitignore); regenerate with this script.

Usage: python download_boundaries_russia_subjects.py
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

API = "https://www.geoboundaries.org/api/current/gbOpen/RUS/ADM1/"
NE_URL = "https://naciscdn.org/naturalearth/10m/physical/ne_10m_geography_regions_polys.zip"
OUT_DIR = schema.RAW_DIR / "russia" / "geoboundaries_adm1"
META = OUT_DIR / "geoBoundaries-RUS-ADM1.meta.json"
GEO = OUT_DIR / "geoBoundaries-RUS-ADM1.geojson"
NE = OUT_DIR / "ne_10m_geography_regions_polys.zip"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Russia federal subjects — geoBoundaries gbOpen RUS ADM1; Natural Earth geography regions

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `{boundaryID}`
  ({admUnitCount} units, year represented {boundaryYearRepresented}, built {buildDate}).
- **Origin of the geometry**: {boundarySource} ({boundarySourceURL}); source data update {sourceDataUpdateDate}.
- **API record**: {api}
- **Geometry file**: {gj}
- **Natural Earth**: {ne} (1:10m physical "geography regions" polygons, public domain; only the polygon
  NAME = "URAL MOUNTAINS" is used, to select the subjects that touch the Urals).
- **Download date**: {date}
- **Licence**: {boundaryLicense} as stated by geoBoundaries (licence source: {licenseSource}). Attribution
  "geoBoundaries (OpenStreetMap contributors)" is required. Natural Earth: public domain.
- **Why this source**: GISCO NUTS does not cover Russia and Rosstat publishes no downloadable boundaries (its
  servers reset every connection from the machine running the pipeline); PROGRESS.md Phase 0b R5 allows
  geoBoundaries, citing its origin, where there is no official geometry.
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_russia_subjects.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_russia_subjects.py` -> `data/boundaries/RUSUBJ2017.*`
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
    ne_raw = get(NE_URL)
    for path, content, url in ((META, meta_raw, API), (GEO, geo_raw, meta["gjDownloadURL"]), (NE, ne_raw, NE_URL)):
        path.write_bytes(content)
        sha = hashlib.sha256(content).hexdigest()
        lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
        print(path, len(content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API, gj=meta["gjDownloadURL"], ne=NE_URL, date=dt.date.today().isoformat(),
                         files="\n".join(lines), **meta),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
