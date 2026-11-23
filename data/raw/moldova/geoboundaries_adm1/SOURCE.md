# Moldova raioane and municipalities — geoBoundaries gbOpen MDA ADM1

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `MDA-ADM1-25212430`
  (37 units, year represented 2020, built Dec 12, 2023).
- **Origin of the geometry**: UNHCR, OCHA FISS (data.humdata.org/dataset/moldova-administrative-level-0-1-boundaries); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/MDA/ADM1/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/MDA/ADM1/geoBoundaries-MDA-ADM1.geojson
- **Download date**: 2026-11-23
- **Licence**: Creative Commons Attribution 3.0 Intergovernmental Organisations (CC BY 3.0 IGO) as stated by geoBoundaries (licence source: data.humdata.org/dataset/moldova-administrative-level-0-1-boundaries). Attribution
  "geoBoundaries (UNHCR, OCHA)" is required.
- **Why this source**: GISCO NUTS 2024 does not cover Moldova and the National Bureau of Statistics publishes no
  downloadable boundaries; PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its origin, where there is no official
  geometry.
- **Caveat**: the boundaries represent 2020; the 2014 census figures refer to the same
  first-level units (no territorial reform in between; the figures are never redistributed, only drawn on this
  geometry). The census did not enumerate the Left Bank of the Dniester (Transnistria) nor Bender: both are drawn
  as "no data".
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_moldova_raions.py`):
  - `geoBoundaries-MDA-ADM1.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/MDA/ADM1/ (1813 bytes, SHA-256 58905a16af710469d0bdd9201bb91f28428d0b91798355079211bde6f433b75f)
  - `geoBoundaries-MDA-ADM1.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/MDA/ADM1/geoBoundaries-MDA-ADM1.geojson (595126 bytes, SHA-256 2358d3f23e7199eb8296d8859c09640c4db9f0a9cef31a429708015ee0aea9b6)
- **Transform**: `pipeline/transform_boundaries_moldova_raions.py` -> `data/boundaries/MDRAI2020.*`.
