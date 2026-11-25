# Guernsey (country outline) — geoBoundaries gbOpen GGY ADM0

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `GGY-ADM0-78196341`
  (1 units, year represented 2021, built Dec 12, 2023).
- **Origin of the geometry**: raster2polygon from Sentinel-2 10m Land Cover where Image Year = 2021 / exclude gridcode = 1 (water) / dissolve / processed by IMB (env1.arcgis.com/arcgis/rest/services/Sentinel2_10m_LandCover/ImageServer); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/GGY/ADM0/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/GGY/ADM0/geoBoundaries-GGY-ADM0.geojson
- **Download date**: 2026-11-25
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0) as stated by geoBoundaries (licence source: sentinel.esa.int/documents/247904/690755/Sentinel_Data_Legal_Notice). Cited as
  "geoBoundaries (OpenStreetMap contributors, ODbL)".
- **Why this source**: GISCO does not cover Guernsey; PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its
  origin, where no official geometry is used. Guernsey is drawn as one unit (QUESTIONS.md Q42 = B).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_guernsey_country.py`):
  - `geoBoundaries-GGY-ADM0.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/GGY/ADM0/ (1882 bytes, SHA-256 4d7bc8009ed40929a0d0f1eb1ee3907a1ee5dd2a4f70d7f8f3978d78ce1028f1)
  - `geoBoundaries-GGY-ADM0.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/GGY/ADM0/geoBoundaries-GGY-ADM0.geojson (184190 bytes, SHA-256 a05a097b9ae50942270600237ceb20d62a782707b25cd4ca91af6ae9d6397bda)
- **Transform**: `pipeline/transform_boundaries_guernsey_country.py` -> `data/boundaries/MCADM2017.*`.
