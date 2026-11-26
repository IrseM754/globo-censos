"""Download the boundaries of the six Faroese regions (sýslur) from OpenStreetMap (OSM API v0.6).

The 2011 census of Hagstova Føroya is published by seven places of usual residence (Norðoyar, Eysturoy, N-streymoy,
S-streymoy, Vágar, Sandoy, Suðuroy). There is no official geometry of those units; QUESTIONS.md Q41 = A: draw the six
sýslur of OpenStreetMap and add N-streymoy + S-streymoy into Streymoy. geoBoundaries has only the country outline and
the Overpass servers were saturated, so the six relations are read from the main OSM API (a handful of requests,
one per second, well inside its usage policy):

  relation 52939 (Føroyar, admin_level 2)   -> its six "subarea" members (admin_level 6, the sýslur)
  relation/<id>/full                         -> each sýsla with its ways and nodes (OSM XML)

Saves, as-is, to data/raw/faroe/osm_sysla/:
  country_52939.osm.xml          (the country relation: the list of subareas)
  sysla_<id>.osm.xml             (each sýsla, full)
and a SOURCE.md (SHA-256 recorded). The XML files are kept out of git like the other raw geometries (.gitignore);
regenerate with this script. Licence: ODbL 1.0, "© OpenStreetMap contributors".

Usage: python download_boundaries_faroe_regions.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://api.openstreetmap.org/api/0.6"
COUNTRY_RELATION = 52939
OUT_DIR = schema.RAW_DIR / "faroe" / "osm_sysla"
HEADERS = {"User-Agent": "census-globe-pipeline"}
EXPECTED = 6

SOURCE_MD = """# Faroe Islands regions (sýslur) — OpenStreetMap

- **Publisher**: OpenStreetMap contributors, main API v0.6 ({api}).
- **Relations**: country relation {country} (Føroyar, admin_level 2) and its {n} "subarea" members, the sýslur
  (admin_level 6): {names}.
- **Download date**: {date}
- **Licence**: Open Data Commons Open Database License 1.0 (https://www.openstreetmap.org/copyright). Cited as
  "© OpenStreetMap contributors (ODbL)".
- **Why this source**: no official geometry of the Faroese regions was found; geoBoundaries has only the country
  outline. QUESTIONS.md Q41 = A: the six OSM sýslur, with the census units N-streymoy and S-streymoy added into
  Streymoy.
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_faroe_regions.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_faroe_regions.py` -> `data/boundaries/FOSYS2026.*` and the whole-Faroe polygon `FOADM2026.*` (union of the sýslur).
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        r = requests.get(url, headers=HEADERS, timeout=300)
        if r.status_code < 500:
            r.raise_for_status()
            return r.content
        time.sleep(5 * (attempt + 1))
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    url = f"{API}/relation/{COUNTRY_RELATION}"
    content = get(url)
    saved.append((OUT_DIR / f"country_{COUNTRY_RELATION}.osm.xml", content, url))
    root = ET.fromstring(content)
    ids = [m.get("ref") for m in root.iter("member") if m.get("type") == "relation" and m.get("role") == "subarea"]
    if len(ids) != EXPECTED:
        raise ValueError(f"expected {EXPECTED} subareas, found {ids}")
    names = []
    for rid in ids:
        time.sleep(1)
        url = f"{API}/relation/{rid}/full"
        content = get(url)
        rel = next(r for r in ET.fromstring(content).iter("relation") if r.get("id") == rid)
        tags = {t.get("k"): t.get("v") for t in rel.iter("tag")}
        if tags.get("admin_level") != "6" or tags.get("boundary") != "administrative":
            raise ValueError(f"relation {rid} is not an admin_level 6 boundary: {tags}")
        names.append(f"{tags.get('name')} ({rid})")
        saved.append((OUT_DIR / f"sysla_{rid}.osm.xml", content, url))
    lines = []
    for path, content, url in saved:
        path.write_bytes(content)
        lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        print(path, len(content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API, country=COUNTRY_RELATION, n=len(ids), names=", ".join(names),
                         date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
