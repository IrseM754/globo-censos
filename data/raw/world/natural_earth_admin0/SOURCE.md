# Natural Earth — Admin 0 countries (1:10m)

- **URL**: https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip
- **Download date**: 2026-11-22
- **Licence**: public domain (https://www.naturalearthdata.com/about/terms-of-use/): "No permission is needed to use Natural Earth. Crediting the authors is unnecessary" — credited anyway as "Made with Natural Earth".
- **Version**: 5.1.1
- **Resolution**: 1:10 million (the most detailed Natural Earth scale).
- **Content**: one polygon per country or dependency (`ADM0_A3`, `ISO_A2_EH`, `NAME_EN`, `CONTINENT`), de facto boundaries as drawn by Natural Earth.
- **Use in this project**: only the world background of the map — "not covered" (outside the United States, Canada and Europe) and "no data" for covered countries that no data layer draws yet. Never a source of figures.
- **Reproduce**: `pipeline/download_natural_earth.py`, then `pipeline/build_dev_geojson.py world_admin0`.
