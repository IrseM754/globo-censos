# Armenia marzes — OCHA COD-AB (source: Government of Armenia)

- **Publisher**: OCHA, Humanitarian Data Exchange, dataset "Armenia - Subnational Administrative Boundaries" (`cod-ab-arm`, last modified 2026-01-26T15:10:13.079287).
- **Origin of the geometry**: Government of Armenia (various agencies - see metadata) (HDX field `dataset_source`); layer `arm_admin1`, units valid from
  2023-10-02 (field `valid_on`, version v01).
- **API record**: https://data.humdata.org/api/3/action/package_show?id=cod-ab-arm
- **Download date**: 2026-11-24
- **Licence**: Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO) as stated on HDX. Attribution "Government of Armenia, via OCHA COD-AB" is required.
- **Why this source**: GISCO NUTS 2024 does not cover Armenia; official geometry where it exists (PROGRESS.md
  Phase 0b R5).
- **Units** (layer `arm_admin1`, 11): the city of Yerevan and the 10 marzes, the same units as the marz tables of
  the 2022 census (figures are never redistributed, only drawn on this geometry).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_armenia_marzes.py`):
  - `cod-ab-arm.package.json` — https://data.humdata.org/api/3/action/package_show?id=cod-ab-arm (43349 bytes, SHA-256 b6fe17bc257d58871b1e68fc4a54e2d86477157ed37f149f7628806d21cd7c36)
  - `arm_admin_boundaries.shp.zip` — https://data.humdata.org/dataset/37b89555-ef3e-4b26-a1ba-070318016853/resource/da491e09-e20a-4f5e-9977-75df5d3401bf/download/arm_admin_boundaries.shp.zip (1041261 bytes, SHA-256 e4450b7fb1cc144f9f6aaee3ea80f7fe6fa54750f1178593cf4f27eceb5fab73)
- **Transform**: `pipeline/transform_boundaries_armenia_marzes.py` -> `data/boundaries/AMADM2023.*`.
