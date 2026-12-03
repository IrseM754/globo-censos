# Statistics Canada — 2021 Census Cartographic Boundary Files (census divisions, provinces/territories)

- **Service**: https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Cartographic_boundary_files/MapServer (ArcGIS REST, StatCan Statistical Geomatics Centre)
  - census divisions: layer 4 `lcd_000b21s_e` -> `lcd_000b21s_e.geojson`
  - provinces and territories: layer 0 `lpr_000b21s_e` -> `lpr_000b21s_e.geojson`
- **Query**: `where=1=1`, `outFields=*`, `outSR=4326`, `maxAllowableOffset=0.0005` (server-side
  generalisation of ~50 m), `f=geojson`, paged by `resultOffset`.
- **Downloaded**: 2026-11-22
- **Licence**: Statistics Canada Open Licence
  (https://www.statcan.gc.ca/en/reference/licence).
- **Reference year**: 2021 Census geography (`CD2021`, `PR2021`).
- **Why not the zip**: the canonical download page
  (https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm)
  is behind a Cloudflare challenge that rejects automated clients; the REST service publishes the
  same Cartographic Boundary File layers.
- **Note**: these are the *cartographic* boundary files (clipped to the shoreline: coastal water
  and the Great Lakes are not part of any region), not the *digital* ones (which extend into water).
- **Region codes**: `CDUID` (4 digits, province+division) for census divisions, `PRUID`
  (2 digits) for provinces/territories. `DGUID` is also kept.
- **Canada as one unit**: StatCan publishes no country boundary file (the service has no country layer);
  `data/boundaries/CA2021_country.geojson` is the dissolve (geometric union) of the cleaned province/territory
  polygons, made by `pipeline/transform_boundaries_canada.py`. Geometry only; its figures are the ones StatCan
  publishes for Canada.
