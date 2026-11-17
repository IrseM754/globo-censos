# U.S. Census Bureau — Cartographic Boundary Files (counties and states)

- **URLs**:
  - counties: https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip
  - states: https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_500k.zip
- **Download date**: 2026-11-17
- **Licence**: public domain (U.S. Government Work).
- **Reference year**: 2024 (`CB2024`).
- **Resolution**: 1:500,000 (`500k`), generalised for web maps (do not use for fine geodetic analysis).
- **Content**:
  - counties (`cb_2024_us_county_500k`): one polygon per county or equivalent (Louisiana parishes, Alaska boroughs/census areas, independent cities...). `GEOID` (5-digit FIPS, state+county) is the official region code — priority level (Q3).
  - states (`cb_2024_us_state_500k`): one polygon per state + DC + territories. `GEOID` (2-digit FIPS) is the official region code — additional selectable level (Q3).
- **Format**: shapefile (.shp/.dbf/.shx/.prj) inside each zip.
