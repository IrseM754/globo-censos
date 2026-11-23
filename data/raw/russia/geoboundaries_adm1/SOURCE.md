# Russia federal subjects — geoBoundaries gbOpen RUS ADM1; Natural Earth geography regions

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `RUS-ADM1-28173009`
  (83 units, year represented 2017, built Dec 12, 2023).
- **Origin of the geometry**: OpenStreetMap, Wambacher (wambachers-osm.website/boundaries/); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/RUS/ADM1/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/RUS/ADM1/geoBoundaries-RUS-ADM1.geojson
- **Natural Earth**: https://naciscdn.org/naturalearth/10m/physical/ne_10m_geography_regions_polys.zip (1:10m physical "geography regions" polygons, public domain; only the polygon
  NAME = "URAL MOUNTAINS" is used, to select the subjects that touch the Urals).
- **Download date**: 2026-11-23
- **Licence**: Open Data Commons Open Database License 1.0 as stated by geoBoundaries (licence source: www.openstreetmap.org/copyright). Attribution
  "geoBoundaries (OpenStreetMap contributors)" is required. Natural Earth: public domain.
- **Why this source**: GISCO NUTS does not cover Russia and Rosstat publishes no downloadable boundaries (its
  servers reset every connection from the machine running the pipeline); PROGRESS.md Phase 0b R5 allows
  geoBoundaries, citing its origin, where there is no official geometry.
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_russia_subjects.py`):
  - `geoBoundaries-RUS-ADM1.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/RUS/ADM1/ (1759 bytes, SHA-256 0e6a1c4291cc48a548a5ee25a3e105b89be2424f3480bf963cdc17ffa3b1a4f6)
  - `geoBoundaries-RUS-ADM1.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/RUS/ADM1/geoBoundaries-RUS-ADM1.geojson (59162098 bytes, SHA-256 b86ab28823569a4ec881091b0c8608ae31194cb2b195943b8b34fbd56f492320)
  - `ne_10m_geography_regions_polys.zip` — https://naciscdn.org/naturalearth/10m/physical/ne_10m_geography_regions_polys.zip (2038519 bytes, SHA-256 cb7b9db200284ed1551f20eacc7f3333e9b5f311c19f7cb2670694529f688682)
- **Transform**: `pipeline/transform_boundaries_russia_subjects.py` -> `data/boundaries/RUSUBJ2017.*`
  (region_id = ISO 3166-2 code in geoBoundaries `shapeISO`).
