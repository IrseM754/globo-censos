# Statistics Canada — 2021 Census Digital Boundary Files (census divisions, provinces/territories)

- **Service**: https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Digital_boundary_files/MapServer (ArcGIS REST, StatCan Statistical Geomatics Centre)
  - census divisions: layer 4 `lcd_000a21s_e` -> `lcd_000a21s_e.geojson`
  - provinces and territories: layer 0 `lpr_000a21s_e` -> `lpr_000a21s_e.geojson`
- **Query**: `where=1=1`, `outFields=*`, `outSR=4326`, `maxAllowableOffset=0.01` (server-side
  generalisation of ~1 km), `f=geojson`, paged by `resultOffset`.
- **Downloaded**: 2026-11-17
- **Licence**: Statistics Canada Open Licence
  (https://www.statcan.gc.ca/en/reference/licence).
- **Reference year**: 2021 Census geography (`CD2021`, `PR2021`).
- **Why not the zip**: the canonical download page
  (https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm)
  is behind a Cloudflare challenge that rejects automated clients; the REST service publishes the
  same Digital Boundary File layers.
- **Note**: these are *digital* boundary files (they include coastal water), not the *cartographic*
  ones; fine for a world-scale globe.
- **Region codes**: `CDUID` (4 digits, province+division) for census divisions, `PRUID`
  (2 digits) for provinces/territories. `DGUID` is also kept.
