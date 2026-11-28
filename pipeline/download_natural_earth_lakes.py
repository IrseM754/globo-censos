r"""Download the Natural Earth lakes (1:10m) and their detailed supplements for Europe and North America,
as published, untransformed (2026-11-28, user request: "the lakes in Canada are not portrayed").

Used only to draw lakes as water above the regions of the map: census divisions, NUTS regions and other
statistical units include inland water, so without this layer large lakes (Great Bear, Great Slave, Winnipeg,
Ladoga, Onega, Vänern...) are painted as land. No census figure comes from these files and no region geometry
is changed: the lakes are only drawn on top.

Usage:  .venv\Scripts\python.exe pipeline/download_natural_earth_lakes.py

  -> data/raw/world/natural_earth_lakes/ne_10m_lakes*.zip (not versioned) + SOURCE.md
"""
from __future__ import annotations

import sys
import zipfile
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://naciscdn.org/naturalearth/10m/physical/"
FILES = ["ne_10m_lakes.zip", "ne_10m_lakes_europe.zip", "ne_10m_lakes_north_america.zip"]
OUT_DIR = ROOT / "data" / "raw" / "world" / "natural_earth_lakes"

SOURCE_MD = """# Natural Earth — Lakes (1:10m) with the Europe and North America supplements

- **URLs**:
{urls}
- **Download date**: {fecha}
- **Licence**: public domain (https://www.naturalearthdata.com/about/terms-of-use/): "No permission is \
needed to use Natural Earth. Crediting the authors is unnecessary" — credited anyway as "Made with Natural Earth".
- **Versions**: {versions}
- **Content**: lake and reservoir polygons (`name`, `scalerank`); the supplements add smaller lakes of Europe and \
North America at the same scale.
- **Use in this project**: only drawn as water above the regions of the map (statistical units include inland \
water). Never a source of figures; region geometries are not modified.
- **Reproduce**: `pipeline/download_natural_earth_lakes.py`, then `pipeline/build_dev_geojson.py world_lakes`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    versions = []
    for name in FILES:
        r = requests.get(BASE + name, timeout=300, headers={"User-Agent": "globo-censos data pipeline"})
        r.raise_for_status()
        path = OUT_DIR / name
        path.write_bytes(r.content)
        with zipfile.ZipFile(path) as z:
            vfile = next((n for n in z.namelist() if n.lower().endswith(".version.txt")), None)
            version = z.read(vfile).decode("utf-8", "replace").strip() if vfile else "not stated"
        versions.append(f"{name} {version}")
        print(f"{path} ({path.stat().st_size / 1e6:.1f} MB), version {version}")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        urls="\n".join(f"  - {BASE}{n}" for n in FILES), fecha=date.today().isoformat(),
        versions="; ".join(versions)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
