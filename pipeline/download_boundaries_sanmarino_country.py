"""Download the outline of San Marino (the whole country, one unit) from geoBoundaries (gbOpen, SMR ADM0).

San Marino has no regional figures for our variables (only the whole country: QUESTIONS.md Q40 = A), so it is drawn
as one unit. GISCO does not cover San Marino (it is a hole in the Italian NUTS/LAU geometry), so the open
geoBoundaries release is used, as for the other countries without NUTS/LAU geometry (PROGRESS.md, Phase 0b R5:
"official if it exists; otherwise geoBoundaries, citing its origin"). geoBoundaries takes this outline from
OpenStreetMap (ODbL 1.0, "© OpenStreetMap contributors"); it is much finer than Natural Earth (930 vertices).

Saves, as-is, to data/raw/san_marino/geoboundaries_adm0/:
  geoBoundaries-SMR-ADM0.meta.json   (geoBoundaries API record: source, licence, build date, unit count)
  geoBoundaries-SMR-ADM0.geojson     (full-resolution boundaries, EPSG:4326)
and a SOURCE.md (SHA-256 recorded). The GeoJSON is kept out of git like the other raw geometries
(.gitignore); regenerate with this script.

Usage: python download_boundaries_sanmarino_country.py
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

API = "https://www.geoboundaries.org/api/current/gbOpen/SMR/ADM0/"
OUT_DIR = schema.RAW_DIR / "san_marino" / "geoboundaries_adm0"
META = OUT_DIR / "geoBoundaries-SMR-ADM0.meta.json"
GEO = OUT_DIR / "geoBoundaries-SMR-ADM0.geojson"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# San Marino (country outline) — geoBoundaries gbOpen SMR ADM0

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `{boundaryID}`
  ({admUnitCount} units, year represented {boundaryYearRepresented}, built {buildDate}).
- **Origin of the geometry**: {boundarySource} ({boundarySourceURL}); source data update {sourceDataUpdateDate}.
- **API record**: {api}
- **Geometry file**: {gj}
- **Download date**: {date}
- **Licence**: {boundaryLicense} as stated by geoBoundaries (licence source: {licenseSource}). Cited as
  "geoBoundaries (OpenStreetMap contributors, ODbL)".
- **Why this source**: GISCO does not cover San Marino; PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its
  origin, where no official geometry is used. San Marino is drawn as one unit (QUESTIONS.md Q40 = A).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_sanmarino_country.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_sanmarino_country.py` -> `data/boundaries/SMADM2017.*`.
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
