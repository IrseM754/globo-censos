"""Download the official boundaries of Estonia's 15 counties (EHAK, maintained by the Estonian Land Board,
Maa-amet) from the public WFS of the Estonian Ministry of Climate (gsavalik.envir.ee, layer
`ehak:maakondade_piirid`), as GeoJSON in EPSG:4326.

The Land Board's own geoportal (geoportaal.maaamet.ee / maaruum.ee) answers with a Cloudflare challenge
to scripts, so this mirror service is used. Saved as-is to data/raw/estonia/ehak_counties/ with a
SOURCE.md (SHA-256 recorded). ~23 MB -> not versioned (.gitignore); regenerate with this script.

Usage: python download_boundaries_estonia_counties.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

URL = ("https://gsavalik.envir.ee/geoserver/wfs?service=WFS&version=2.0.0&request=GetFeature"
       "&typeNames=ehak:maakondade_piirid&outputFormat=application/json&srsName=EPSG:4326")
OUT_DIR = schema.RAW_DIR / "estonia" / "ehak_counties"
OUT = OUT_DIR / "maakondade_piirid.geojson"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Estonian counties (EHAK maakonnad) — official boundaries

- **Data owner**: Estonian Land Board (Maa-amet; now Maa- ja Ruumiamet), administrative and settlement division
  (EHAK). Layer abstract: "Eesti maakondade piiride ruumikujud kehtiva seisuga, uuendatakse iga päev. Andmeid
  haldab Maa-amet." (current county boundaries, updated daily, managed by the Land Board). Metadata record:
  https://metadata.geoportaal.ee/geonetwork/srv/api/records/maaamet_haldus_asustus
- **Service**: OGC WFS of the Estonian Ministry of Climate (Kliimaministeerium), layer `ehak:maakondade_piirid`:
  {url}
- **Download date**: {date}
- **Licence**: CC BY 4.0 — service statement: data without layer-specific terms are published under
  https://creativecommons.org/licenses/by/4.0/ citing the Ministry of Climate as the source; derived works should
  cite the data owner (Estonian Land Board).
- **Reference**: county boundaries in force on the download date. Every one of the 15 county versions began between
  2013 and 2017 (`vers_algus`) and has not ended (`vers_lopp` empty), so they are the boundaries in force on the
  2021 census moment (31 December 2021). The transform checks this.
- **File**: `maakondade_piirid.geojson` ({size} bytes, SHA-256 {sha}). Not versioned (size); regenerate with
  `pipeline/download_boundaries_estonia_counties.py`.
- **Transform**: `pipeline/transform_boundaries_estonia_counties.py` -> `data/boundaries/EHAK2017.*`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers=HEADERS, timeout=300)
    r.raise_for_status()
    OUT.write_bytes(r.content)
    sha = hashlib.sha256(r.content).hexdigest()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(url=URL, date=dt.date.today().isoformat(), size=len(r.content), sha=sha),
        encoding="utf-8")
    print(OUT, len(r.content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
