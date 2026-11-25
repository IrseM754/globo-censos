# Isle of Man (country outline) — geoBoundaries gbOpen IMN ADM0

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `IMN-ADM0-33885001`
  (1 units, year represented 2021, built Dec 12, 2023).
- **Origin of the geometry**: raster2polygon from Sentinel-2 10m Land Cover where Image Year = 2021 / exclude gridcode = 1 (water) / dissolve / processed by IMB (env1.arcgis.com/arcgis/rest/services/Sentinel2_10m_LandCover/ImageServer); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/IMN/ADM0/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/IMN/ADM0/geoBoundaries-IMN-ADM0.geojson
- **Download date**: 2026-11-25
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0) as stated by geoBoundaries (licence source: sentinel.esa.int/documents/247904/690755/Sentinel_Data_Legal_Notice). Cited as
  "geoBoundaries (Sentinel-2 land cover, CC BY 4.0)".
- **Why this source**: GISCO NUTS/LAU do not cover the Isle of Man; PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its
  origin, where no official geometry is used. The Isle of Man is drawn as one unit (census figures for the whole island only).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_isle_of_man_country.py`):
  - `geoBoundaries-IMN-ADM0.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/IMN/ADM0/ (1905 bytes, SHA-256 b8533f6d6e8faad79df1f8cfb545438fc2df5109fd38202844ec44422adfdeb5)
  - `geoBoundaries-IMN-ADM0.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/IMN/ADM0/geoBoundaries-IMN-ADM0.geojson (299972 bytes, SHA-256 e0daabd6e33db868f1969e571416450968d8eb7420c63c02ead1ea6b6d8fdc88)
- **Transform**: `pipeline/transform_boundaries_isle_of_man_country.py` -> `data/boundaries/IMADM2021.*`.
