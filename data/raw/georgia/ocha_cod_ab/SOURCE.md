# Georgia regions — OCHA COD-AB (source: Geostat)

- **Publisher**: OCHA, Humanitarian Data Exchange, dataset "Georgia - Subnational Administrative Boundaries" (`cod-ab-geo`, last modified 2026-01-26T15:34:47.818872).
- **Origin of the geometry**: National Statistics Office of Georgia [Administraciuli erTeulebi] (HDX field `dataset_source`), administrative units valid
  from 2019-10-18 (field `valid_on`, version v01).
- **API record**: https://data.humdata.org/api/3/action/package_show?id=cod-ab-geo
- **Download date**: 2026-11-24
- **Licence**: Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO) as stated on HDX. Attribution "Geostat, via OCHA COD-AB" is required.
- **Why this source**: GISCO NUTS 2024 does not cover Georgia; this is Geostat's own geometry (PROGRESS.md Phase 0b
  R5: official geometry where it exists).
- **Units** (layer `geo_admin1`, 13): Tbilisi, the Autonomous Republics of Adjara and Abkhazia, 9 regions (mkhare)
  and the "Provisional Administration" (Georgian administrative unit for the former South Ossetian autonomous
  oblast). The 2014 census figures refer to the same regions (they are never redistributed, only drawn on this
  geometry). The census did not enumerate Abkhazia nor the Tskhinvali region: both are drawn as "no data".
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_georgia_regions.py`):
  - `cod-ab-geo.package.json` — https://data.humdata.org/api/3/action/package_show?id=cod-ab-geo (38853 bytes, SHA-256 241d166cafdee6d8d22b163cd443bec06822a059c3fbec473fe4f93cdb232583)
  - `geo_admin_boundaries.shp.zip` — https://data.humdata.org/dataset/3ee95199-2dfe-40fc-b9bd-b44cc8c91024/resource/2277514d-69fc-406d-9f1b-8407eb149ddd/download/geo_admin_boundaries.shp.zip (9618722 bytes, SHA-256 d9c4359e8020e3b0c0d45619c6895574cb8cf0c66410bd155d9d1b47354465d3)
- **Transform**: `pipeline/transform_boundaries_georgia_regions.py` -> `data/boundaries/GEADM2019.*` (admin 1);
  `pipeline/transform_boundaries_georgia_municipalities.py` -> `data/boundaries/GEMUN2019.*` (admin 2, 70 units; the
  seven former self-governed towns merged into their municipalities in 2017 are dissolved into them -> the 63
  self-governed units of the 2024 census tables).
