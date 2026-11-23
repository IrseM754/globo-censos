"""Download the boundaries of Moldova's first-level units (32 raioane, the municipalities of Chisinau, Balti and
Bender, the Autonomous Territorial Unit of Gagauzia and the Administrative-Territorial Units of the Left Bank of the
Dniester) from geoBoundaries (gbOpen, MDA ADM1).

GISCO NUTS 2024 does not cover Moldova and the National Bureau of Statistics publishes no downloadable boundary
files with the 2014 census, so the open geoBoundaries release is used, as foreseen for the countries without
NUTS/LAU geometry (PROGRESS.md, Phase 0b R5: "official if it exists; otherwise geoBoundaries, citing its origin"),
as for Belarus and Ukraine. geoBoundaries takes this layer from UNHCR / OCHA (HDX), licence CC BY 3.0 IGO.

Saves, as-is, to data/raw/moldova/geoboundaries_adm1/:
  geoBoundaries-MDA-ADM1.meta.json   (geoBoundaries API record: source, licence, build date, unit count)
  geoBoundaries-MDA-ADM1.geojson     (full-resolution boundaries, EPSG:4326)
and a SOURCE.md (SHA-256 recorded). The GeoJSON is kept out of git like the other raw geometries
(.gitignore); regenerate with this script.

Usage: python download_boundaries_moldova_raions.py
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

API = "https://www.geoboundaries.org/api/current/gbOpen/MDA/ADM1/"
OUT_DIR = schema.RAW_DIR / "moldova" / "geoboundaries_adm1"
META = OUT_DIR / "geoBoundaries-MDA-ADM1.meta.json"
GEO = OUT_DIR / "geoBoundaries-MDA-ADM1.geojson"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Moldova raioane and municipalities — geoBoundaries gbOpen MDA ADM1

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `{boundaryID}`
  ({admUnitCount} units, year represented {boundaryYearRepresented}, built {buildDate}).
- **Origin of the geometry**: {boundarySource} ({boundarySourceURL}); source data update {sourceDataUpdateDate}.
- **API record**: {api}
- **Geometry file**: {gj}
- **Download date**: {date}
- **Licence**: {boundaryLicense} as stated by geoBoundaries (licence source: {licenseSource}). Attribution
  "geoBoundaries (UNHCR, OCHA)" is required.
- **Why this source**: GISCO NUTS 2024 does not cover Moldova and the National Bureau of Statistics publishes no
  downloadable boundaries; PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its origin, where there is no official
  geometry.
- **Caveat**: the boundaries represent {boundaryYearRepresented}; the 2014 census figures refer to the same
  first-level units (no territorial reform in between; the figures are never redistributed, only drawn on this
  geometry). The census did not enumerate the Left Bank of the Dniester (Transnistria) nor Bender: both are drawn
  as "no data".
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_moldova_raions.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_moldova_raions.py` -> `data/boundaries/MDRAI2020.*`.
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
