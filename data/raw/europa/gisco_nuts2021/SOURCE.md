# GISCO — NUTS boundaries (2021)

- **URL**: https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_01M_2021_4326.geojson
- **Download date**: 2026-11-21
- **Licence**: Eurostat/GISCO — free reuse with acknowledgement of the source (https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics).
- **Reference year (NUTS version)**: 2021 (`NUTS2021`, in force in the EU from 1 January 2021 to 31 December 2023; the classification used by the Eurostat Census 2021 hub tables `cens_21*_r3`).
- **Resolution**: 1:1 million (`01M`), the most detailed scale GISCO publishes.
- **Content**: the four NUTS levels in a single file (`LEVL_CODE` 0, 1, 2, 3), all EU/EFTA/candidate countries published by GISCO. `NUTS_ID` is the official region code.
- **CRS**: EPSG:4326 (lon/lat).
- **Reproduce**: `pipeline/download_boundaries_gisco.py 2021` + `pipeline/transform_boundaries_gisco.py 2021`.
