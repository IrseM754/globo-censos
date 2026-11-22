r"""Download the Natural Earth admin-0 countries (1:10m) as published, untransformed (Phase 0b, R4).

Used only for the world background of the single Mercator map: the countries outside the
covered area (United States, Canada, Europe as a continent) are drawn as hatched grey
"not covered", and the covered countries that no data layer draws yet as "no data"
(see config/world_coverage.yaml and pipeline/build_dev_geojson.py). No census figure
comes from this file.

Usage:  .venv\Scripts\python.exe pipeline/download_natural_earth.py

  -> data/raw/world/natural_earth_admin0/ne_10m_admin_0_countries.zip (~5 MB, not versioned) + SOURCE.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
URL = "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip"
OUT_DIR = ROOT / "data" / "raw" / "world" / "natural_earth_admin0"
ZIP = OUT_DIR / "ne_10m_admin_0_countries.zip"

SOURCE_MD = """# Natural Earth — Admin 0 countries (1:10m)

- **URL**: {url}
- **Download date**: {fecha}
- **Licence**: public domain (https://www.naturalearthdata.com/about/terms-of-use/): "No permission is \
needed to use Natural Earth. Crediting the authors is unnecessary" — credited anyway as "Made with Natural Earth".
- **Version**: {version}
- **Resolution**: 1:10 million (the most detailed Natural Earth scale).
- **Content**: one polygon per country or dependency (`ADM0_A3`, `ISO_A2_EH`, `NAME_EN`, `CONTINENT`), de facto \
boundaries as drawn by Natural Earth.
- **Use in this project**: only the world background of the map — "not covered" (outside the United States, \
Canada and Europe) and "no data" for covered countries that no data layer draws yet. Never a source of figures.
- **Reproduce**: `pipeline/download_natural_earth.py`, then `pipeline/build_dev_geojson.py world_admin0`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=300, headers={"User-Agent": "globo-censos data pipeline"})
    r.raise_for_status()
    ZIP.write_bytes(r.content)
    import zipfile

    version = "not stated in the archive"
    with zipfile.ZipFile(ZIP) as z:
        names = z.namelist()
        vfile = next((n for n in names if n.lower().endswith(".version.txt")), None)
        if vfile:
            version = z.read(vfile).decode("utf-8", "replace").strip()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(url=URL, fecha=date.today().isoformat(), version=version), encoding="utf-8"
    )
    print(f"{ZIP} ({ZIP.stat().st_size / 1e6:.1f} MB), version {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
