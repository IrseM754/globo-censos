"""Descarga las fronteras NUTS de GISCO (Eurostat) tal cual, sin transformar.

Uso:  .venv\\Scripts\\python.exe pipeline/download_boundaries_gisco.py

Escribe:
  data/raw/europa/gisco/NUTS_RG_20M_2024_4326.geojson
  data/raw/europa/gisco/SOURCE.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "europa" / "gisco"
URL = "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_20M_2024_4326.geojson"
FILENAME = "NUTS_RG_20M_2024_4326.geojson"

SOURCE_MD = """# GISCO — fronteras NUTS

- **URL**: {url}
- **Fecha de descarga**: {fecha}
- **Licencia**: Eurostat/GISCO — reutilización libre con cita de la fuente \
(https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics).
- **Año de referencia (versión NUTS)**: 2024 (`NUTS2024`, vigente en la UE desde el 1 de enero de 2024).
- **Resolución**: 1:20 millón (`20M`), geometrías simplificadas aptas para un mapa mundial completo.
- **Contenido**: los cuatro niveles NUTS en un solo fichero (`LEVL_CODE` 0, 1, 2, 3), todos los países \
de la UE/EFTA/candidatos que publica GISCO. `NUTS_ID` es el código de región oficial.
- **CRS**: EPSG:4326 (lon/lat).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / FILENAME
    print(f"Descargando {URL} ...")
    resp = requests.get(URL, timeout=120)
    resp.raise_for_status()
    out_path.write_bytes(resp.content)
    print(f"Guardado: {out_path} ({len(resp.content) / 1_000_000:.1f} MB)")

    source_path = OUT_DIR / "SOURCE.md"
    source_path.write_text(
        SOURCE_MD.format(url=URL, fecha=date.today().isoformat()),
        encoding="utf-8",
    )
    print(f"Guardado: {source_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
