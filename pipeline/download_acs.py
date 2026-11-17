"""Descarga tablas ACS 5 años (Table-Based Summary File del Census Bureau) tal cual.

La API api.census.gov exige clave (redirige a missing_key.html), asi que se usan los
ficheros masivos del Summary File, que no la necesitan. Cada tabla trae TODAS las
geografias de EE. UU. (estados, condados, ...) en un solo .dat.

Uso:  .venv\\Scripts\\python.exe pipeline/download_acs.py B03002 [B04006 ...]

Escribe en data/raw/eeuu/acs5_<año>/:
  acsdt5y<año>-<tabla>.dat      datos (delimitado por '|')
  Geos<año>5YR.txt              catalogo de geografias (GEO_ID <-> nombre/nivel)
  ACS<año>5YR_Table_Shells.txt  etiquetas oficiales de cada variable
  SOURCE.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
YEAR = 2024  # ACS 5 años 2020-2024
BASE = f"https://www2.census.gov/programs-surveys/acs/summary_file/{YEAR}/table-based-SF"
OUT_DIR = ROOT / "data" / "raw" / "eeuu" / f"acs5_{YEAR}"
COMMON = [f"documentation/Geos{YEAR}5YR.txt", f"documentation/ACS{YEAR}5YR_Table_Shells.txt"]

SOURCE_MD = """# U.S. Census Bureau — American Community Survey 5-Year Estimates {year} (2020-2024), Table-Based Summary File

- **URL base**: {base}/ (`data/5YRData/` y `documentation/`)
- **Tablas descargadas**: {tablas}
- **Fecha de descarga**: {fecha}
- **Licencia**: dominio público (U.S. Government Work).
- **Año de referencia**: {year} (periodo 2020-2024, estimaciones a 5 años).
- **Por qué no la API**: `api.census.gov` exige clave desde hace poco; estos ficheros no.
- **Niveles**: condado (prioritario) y estado, ambos dentro de cada `.dat`; se separan con `Geos{year}5YR.txt`.
- **Ficheros**: `acsdt5y{year}-<tabla>.dat` (datos), `Geos{year}5YR.txt` (geografias),
  `ACS{year}5YR_Table_Shells.txt` (etiquetas oficiales de variables).
"""


def fetch(rel: str, dest: Path) -> None:
    print(f"Descargando {rel} ...")
    with requests.get(f"{BASE}/{rel}", stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(dest, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    print(f"  -> {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)")


def main(tables: list[str]) -> int:
    if not tables:
        print(__doc__)
        return 2
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for rel in COMMON:
        fetch(rel, OUT_DIR / Path(rel).name)
    for t in tables:
        name = f"acsdt5y{YEAR}-{t.lower()}.dat"
        fetch(f"data/5YRData/{name}", OUT_DIR / name)
    present = sorted(p.stem.split("-")[1].upper() for p in OUT_DIR.glob("acsdt5y*.dat"))
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(year=YEAR, base=BASE, tablas=", ".join(present),
                         fecha=date.today().isoformat()),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
