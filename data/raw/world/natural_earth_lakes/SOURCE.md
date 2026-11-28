# Natural Earth — Lakes (1:10m) with the Europe and North America supplements

- **URLs**:
  - https://naciscdn.org/naturalearth/10m/physical/ne_10m_lakes.zip
  - https://naciscdn.org/naturalearth/10m/physical/ne_10m_lakes_europe.zip
  - https://naciscdn.org/naturalearth/10m/physical/ne_10m_lakes_north_america.zip
- **Download date**: 2026-11-28
- **Licence**: public domain (https://www.naturalearthdata.com/about/terms-of-use/): "No permission is needed to use Natural Earth. Crediting the authors is unnecessary" — credited anyway as "Made with Natural Earth".
- **Versions**: ne_10m_lakes.zip 5.0.0; ne_10m_lakes_europe.zip 5.0.0; ne_10m_lakes_north_america.zip 5.0.0
- **Content**: lake and reservoir polygons (`name`, `scalerank`); the supplements add smaller lakes of Europe and North America at the same scale.
- **Use in this project**: only drawn as water above the regions of the map (statistical units include inland water). Never a source of figures; region geometries are not modified.
- **Reproduce**: `pipeline/download_natural_earth_lakes.py`, then `pipeline/build_dev_geojson.py world_lakes`.
