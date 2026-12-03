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
  - nation (derived, `pipeline/transform_boundaries_us.py`): the union of the 50 states and DC of the state file, region_id `US` (GEOID of the Census nation files) — territory of the Census "United States" record (summary level 010, GEO_ID `0100000US`) of the ACS and decennial census, without Puerto Rico and the Island Areas. The Census nation file (`cb_2024_us_nation_5m`/`_20m`) has no 500k version and includes Puerto Rico and the Island Areas, so it is not used. Only geometry is merged.
- **Format**: shapefile (.shp/.dbf/.shx/.prj) inside each zip.
