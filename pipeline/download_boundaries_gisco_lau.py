"""Download the GISCO LAU boundaries and Eurostat's official LAU -> NUTS correspondence, untransformed.

Usage:  .venv\\Scripts\\python.exe pipeline/download_boundaries_gisco_lau.py

Writes (raw files are large and NOT versioned; regenerate with this script):
  data/raw/europa/gisco_lau/LAU_RG_01M_2024_4326.geojson   (~150 MB)
  data/raw/europa/gisco_lau/SOURCE.md
  data/raw/europa/eurostat_lau_nuts/EU-27-LAU-2024-NUTS-2024.xlsx   (~19 MB)
  data/raw/europa/eurostat_lau_nuts/SOURCE.md

LAU 2024 is used (not 2021) because it is the LAU list that Eurostat matched to NUTS 2024,
the NUTS version of data/boundaries/NUTS2024.*; it also has Latvia's post-2021 municipalities,
which the Latvian register data use.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
YEAR = 2024

GISCO_DIR = ROOT / "data" / "raw" / "europa" / "gisco_lau"
GISCO_FILE = f"LAU_RG_01M_{YEAR}_4326.geojson"
GISCO_URL = f"https://gisco-services.ec.europa.eu/distribution/v2/lau/geojson/{GISCO_FILE}"

CORR_DIR = ROOT / "data" / "raw" / "europa" / "eurostat_lau_nuts"
CORR_FILE = f"EU-27-LAU-{YEAR}-NUTS-{YEAR}.xlsx"
CORR_URL = f"https://ec.europa.eu/eurostat/documents/345175/501971/{CORR_FILE}"

GISCO_SOURCE_MD = """# GISCO — Local Administrative Units (LAU) {year}

- **URL**: {url}
- **Dataset page**: https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/local-administrative-units
- **Download date**: {today}
- **Licence**: Eurostat/GISCO — free reuse with acknowledgement of the source \
("© EuroGeographics for the administrative boundaries"); see the dataset page.
- **Reference date**: LAU {year} (situation on 1 January {year}).
- **Resolution**: 1:1 million (`01M`), the only resolution GISCO publishes for LAU.
- **Content**: one polygon per LAU (municipality/commune) for EU, EFTA and some candidate countries \
(includes AL, MK, RS; not ME, BA, XK). `GISCO_ID` = `<country>_<national LAU code>`.
- **CRS**: EPSG:4326 (lon/lat).
- **Not versioned** (~150 MB): regenerate with `pipeline/download_boundaries_gisco_lau.py`.
"""

CORR_SOURCE_MD = """# Eurostat — LAU {year} to NUTS {year} correspondence

- **URL**: {url}
- **Page**: https://ec.europa.eu/eurostat/web/nuts/local-administrative-units
- **Download date**: {today}
- **Licence**: Eurostat — free reuse with acknowledgement of the source \
(https://ec.europa.eu/eurostat/about-us/policies/copyright).
- **Reference date**: LAU {year} lists matched to NUTS {year}.
- **Content**: one sheet per country (EU-27 plus LI, NO, CH, MK, TR) with columns `NUTS3`, `LAU CODE`, \
`EU LAU CODE`, `LAU NAME NATIONAL`, `LAU NAME LATIN`, `CHANGE`, `POPULATION`, … \
Not covered: AL, RS, IS (present in the GISCO geometry but not in this table), ME, BA, XK.
- **Not versioned** (~19 MB): regenerate with `pipeline/download_boundaries_gisco_lau.py`.
"""


def fetch(url: str, out_path: Path) -> None:
    print(f"Downloading {url} ...")
    with requests.get(url, timeout=600, stream=True, headers={"User-Agent": "Mozilla/5.0"}) as resp:
        resp.raise_for_status()
        with out_path.open("wb") as fh:
            for chunk in resp.iter_content(1 << 20):
                fh.write(chunk)
    print(f"Saved: {out_path} ({out_path.stat().st_size / 1_000_000:.1f} MB)")


def main() -> int:
    today = date.today().isoformat()
    for out_dir, fname, url, tmpl in (
        (GISCO_DIR, GISCO_FILE, GISCO_URL, GISCO_SOURCE_MD),
        (CORR_DIR, CORR_FILE, CORR_URL, CORR_SOURCE_MD),
    ):
        out_dir.mkdir(parents=True, exist_ok=True)
        fetch(url, out_dir / fname)
        (out_dir / "SOURCE.md").write_text(tmpl.format(year=YEAR, url=url, today=today), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
