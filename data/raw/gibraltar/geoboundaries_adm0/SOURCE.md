# Gibraltar (country outline) — geoBoundaries gbOpen GIB ADM0

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `GIB-ADM0-6346334`
  (1 units, year represented 2021, built Dec 12, 2023).
- **Origin of the geometry**: raster2polygon from Sentinel-2 10m Land Cover where Image Year = 2021 / exclude gridcode = 1 (water) / dissolve / erase adm0 overlap / processed by IMB (env1.arcgis.com/arcgis/rest/services/Sentinel2_10m_LandCover/ImageServer); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/GIB/ADM0/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/GIB/ADM0/geoBoundaries-GIB-ADM0.geojson
- **Download date**: 2026-11-25
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0) as stated by geoBoundaries (licence source: sentinel.esa.int/documents/247904/690755/Sentinel_Data_Legal_Notice). Cited as
  "geoBoundaries (Sentinel-2 land cover, CC BY 4.0)".
- **Why this source**: GISCO NUTS/LAU do not cover Gibraltar; PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its
  origin, where no official geometry is used. Gibraltar is drawn as one unit (QUESTIONS.md Q43 = A).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_gibraltar_country.py`):
  - `geoBoundaries-GIB-ADM0.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/GIB/ADM0/ (1914 bytes, SHA-256 6d3244dfdb664e0ac2d49b1e0c370622e69267744dcf521baebdb7e5f77c2b9e)
  - `geoBoundaries-GIB-ADM0.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/GIB/ADM0/geoBoundaries-GIB-ADM0.geojson (19752 bytes, SHA-256 66b89469a4956ab5946999b5f5d65c9bb26fea02349a08e2575227703de30ebc)
- **Transform**: `pipeline/transform_boundaries_gibraltar_country.py` -> `data/boundaries/GIADM2021.*`.
