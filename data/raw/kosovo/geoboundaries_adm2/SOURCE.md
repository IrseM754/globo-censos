# Kosovo municipalities — geoBoundaries gbOpen XKX ADM2

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `XKX-ADM2-46174442`
  ("Municipality", 38 units, year represented 2017, built Dec 12, 2023).
- **Origin of the geometry**: OpenStreetMap, Wambacher (wambachers-osm.website/boundaries/); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/XKX/ADM2/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/XKX/ADM2/geoBoundaries-XKX-ADM2.geojson
- **Download date**: 2026-11-20
- **Licence**: Creative Commons Attribution-ShareAlike 2.0 as stated by geoBoundaries (licence source: www.openstreetmap.org/copyright). The geometry is derived
  from OpenStreetMap: attribution "© OpenStreetMap contributors, via geoBoundaries" is required and derived
  geometry is shared under the same terms.
- **Why this source**: GISCO publishes no LAU geometry for Kosovo and the Kosovo Cadastral Agency geoportal
  (geoportal.rks-gov.net) offers no public download/WFS endpoint; QUESTIONS.md Q18 (answered 2026-11-20) accepts
  geoBoundaries citing its origin.
- **Files** (not versioned, ~3 MB; regenerate with `pipeline/download_boundaries_kosovo_municipalities.py`):
  - `geoBoundaries-XKX-ADM2.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/XKX/ADM2/ (1689 bytes, SHA-256 cc64f2198d3ee8e6460c5b834b6577ae902dd90471351a4e873464f546161bf2)
  - `geoBoundaries-XKX-ADM2.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/XKX/ADM2/geoBoundaries-XKX-ADM2.geojson (2922402 bytes, SHA-256 f04b49acd0fee5fa14db1377afa8f1d30b1530643d4aa063133a7b69b04c4b90)
- **Transform**: `pipeline/transform_boundaries_kosovo_municipalities.py` -> `data/boundaries/XKMUN2017.*`
  (names matched to the 38 municipalities of the KAS census 2024 tables; NUTS3 assigned by area overlap with
  GISCO NUTS 2024).
