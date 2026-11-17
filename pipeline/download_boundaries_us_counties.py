"""Descarga las fronteras cartograficas de EE. UU. (Census Bureau) tal cual: condados y estados.

Uso:  .venv\\Scripts\\python.exe pipeline/download_boundaries_us_counties.py

Escribe:
  data/raw/eeuu/census_cb/cb_2024_us_county_500k.zip
  data/raw/eeuu/census_cb/cb_2024_us_state_500k.zip
  data/raw/eeuu/census_cb/SOURCE.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "eeuu" / "census_cb"
FILES = {
    "cb_2024_us_county_500k.zip": "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip",
    "cb_2024_us_state_500k.zip": "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_500k.zip",
}

SOURCE_MD = """# U.S. Census Bureau — Cartographic Boundary Files (condados y estados)

- **URLs**:
  - condados: {url_county}
  - estados: {url_state}
- **Fecha de descarga**: {fecha}
- **Licencia**: dominio publico (U.S. Government Work).
- **Año de referencia**: 2024 (`CB2024`).
- **Resolución**: 1:500 000 (`500k`), generalizada para mapas web (no usar para analisis geodesico fino).
- **Contenido**:
  - condados (`cb_2024_us_county_500k`): un poligono por condado y equivalentes (parroquias de \
Luisiana, boroughs/census areas de Alaska, ciudades independientes...). `GEOID` (FIPS de 5 digitos, \
estado+condado) es el codigo de region oficial — nivel prioritario (Q3).
  - estados (`cb_2024_us_state_500k`): un poligono por estado + DC + territorios. `GEOID` (FIPS de \
2 digitos) es el codigo de region oficial — nivel adicional seleccionable (Q3).
- **Formato**: shapefile (.shp/.dbf/.shx/.prj) dentro de cada zip.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for filename, url in FILES.items():
        out_path = OUT_DIR / filename
        print(f"Descargando {url} ...")
        resp = requests.get(url, timeout=120)
        resp.raise_for_status()
        out_path.write_bytes(resp.content)
        print(f"Guardado: {out_path} ({len(resp.content) / 1_000_000:.1f} MB)")

    source_path = OUT_DIR / "SOURCE.md"
    source_path.write_text(
        SOURCE_MD.format(
            url_county=FILES["cb_2024_us_county_500k.zip"],
            url_state=FILES["cb_2024_us_state_500k.zip"],
            fecha=date.today().isoformat(),
        ),
        encoding="utf-8",
    )
    print(f"Guardado: {source_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
