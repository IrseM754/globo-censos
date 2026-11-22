# GISCO — NUTS boundaries (2024)

- **URL**: https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_01M_2024_4326.geojson
- **Download date**: 2026-11-22
- **Licence**: Eurostat/GISCO — free reuse with acknowledgement of the source (https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics).
- **Reference year (NUTS version)**: 2024 (`NUTS2024`, in force in the EU since 1 January 2024).
- **Resolution**: 1:1 million (`01M`), the most detailed scale GISCO publishes.
- **Content**: the four NUTS levels in a single file (`LEVL_CODE` 0, 1, 2, 3), all EU/EFTA/candidate countries published by GISCO. `NUTS_ID` is the official region code.
- **CRS**: EPSG:4326 (lon/lat).
- **Reproduce**: `pipeline/download_boundaries_gisco.py 2024` + `pipeline/transform_boundaries_gisco.py 2024`.
