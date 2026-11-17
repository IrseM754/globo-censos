# U.S. Census Bureau — Cartographic Boundary Files (condados y estados)

- **URLs**:
  - condados: https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip
  - estados: https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_500k.zip
- **Fecha de descarga**: 2026-11-17
- **Licencia**: dominio publico (U.S. Government Work).
- **Año de referencia**: 2024 (`CB2024`).
- **Resolución**: 1:500 000 (`500k`), generalizada para mapas web (no usar para analisis geodesico fino).
- **Contenido**:
  - condados (`cb_2024_us_county_500k`): un poligono por condado y equivalentes (parroquias de Luisiana, boroughs/census areas de Alaska, ciudades independientes...). `GEOID` (FIPS de 5 digitos, estado+condado) es el codigo de region oficial — nivel prioritario (Q3).
  - estados (`cb_2024_us_state_500k`): un poligono por estado + DC + territorios. `GEOID` (FIPS de 2 digitos) es el codigo de region oficial — nivel adicional seleccionable (Q3).
- **Formato**: shapefile (.shp/.dbf/.shx/.prj) dentro de cada zip.
