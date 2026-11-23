# Ukraine oblasts, Crimea, Kyiv and Sevastopol — geoBoundaries gbOpen UKR ADM1

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `UKR-ADM1-14850775`
  (27 units, year represented 2017, built Dec 12, 2023).
- **Origin of the geometry**: OpenStreetMap, Wambacher (wambachers-osm.website/boundaries/); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/UKR/ADM1/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/UKR/ADM1/geoBoundaries-UKR-ADM1.geojson
- **Download date**: 2026-11-23
- **Licence**: Open Data Commons Open Database License 1.0 as stated by geoBoundaries (licence source: www.openstreetmap.org/copyright). Attribution
  "geoBoundaries (OpenStreetMap contributors)" is required.
- **Why this source**: GISCO NUTS 2024 has Ukraine only as NUTS 0 and Ukrstat publishes no downloadable
  boundaries; PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its origin, where there is no official geometry.
- **Caveat**: the boundaries represent 2017; the 2001 census figures refer to the
  first-level units as they were on 5 December 2001 (the oblast borders did not change in between; the figures are
  never redistributed, only drawn on this geometry).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_ukraine_oblasts.py`):
  - `geoBoundaries-UKR-ADM1.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/UKR/ADM1/ (1743 bytes, SHA-256 7f1d639bb2cafd0a6168933d223a53c852676f89e7e8042dee43b85653d3ff47)
  - `geoBoundaries-UKR-ADM1.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/UKR/ADM1/geoBoundaries-UKR-ADM1.geojson (3919902 bytes, SHA-256 b2f9f4ad2e9be5888523219c0bb46a24332ead16b46305409098048fd361a2d6)
- **Transform**: `pipeline/transform_boundaries_ukraine_oblasts.py` -> `data/boundaries/UAOBL2017.*`
  (region_id = ISO 3166-2 code in geoBoundaries `shapeISO`).
