# Statistics Estonia — population by ethnic nationality and county, 1 January 2026 (RV0222U)

- **Table**: RV0222U "Population by sex, ethnic nationality and county, 1 January" (Estonian: "Rahvastik soo,
  rahvuse ja maakonna järgi, 1. jaanuar").
- **API**: Statistics Estonia PxWeb, https://andmed.stat.ee/api/v1/{en|et}/stat/RV0222U; English (`en`) and Estonian (`et`).
- **Download date**: 2026-11-25
- **Licence**: Creative Commons BY-SA 4.0 — "Statistics Estonia's open data can be shared under Creative Commons (CC)
  licence BY-SA 4.0" (statement on https://andmed.stat.ee/en/stat). Source cited as: Statistics Estonia, population
  statistics. Derived data from this source are shared under the same licence.
- **Reference date**: 1 January 2026 (annual population figures of Statistics Estonia, compiled from the
  population register). Shown as "population register, 1 Jan 2026" (QUESTIONS.md Q11, Q48), never as a census.
- **Extract**: latest year only, sex = "Males and females", every county (including the sub-items Tallinn and Tartu
  city and "County unknown") and every ethnic nationality.
- **Files** (versioned; regenerate with `pipeline/download_stat_estonia_register.py`):
  - `RV0222U.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV0222U (1307 bytes, SHA-256 99ea17caee13237d471def41c7e5fb2b6269b8a79fb92416ef1109e467a084ed)
  - `RV0222U.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV0222U (POST, json-stat2) (2925 bytes, SHA-256 11e11d9008058cbb37ad1649fa4233bcda09e3c5aa729d1629d7e432afe9c760)
  - `RV0222U.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV0222U (1312 bytes, SHA-256 0ea4e0bc4f302b55a08d897467e1be3903222662cda4043345b18e4ba6118370)
  - `RV0222U.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV0222U (POST, json-stat2) (2924 bytes, SHA-256 0fddeee784bf4bd1a4d8b57015e703f8d67f5b93e2da3d2f9524f31318576a55)
- **Variable used** (transform: `pipeline/transform_stat_estonia_register.py`): ethnic nationality -> `ethnicity`,
  whole country (NUTS 0 EE and NUTS 2 EE00) and the 15 counties (`EE_<EHAK county code>`, `data/boundaries/EHAK2017.*`).
  The item "Other ethnic nationalities" is the sum of the eleven nationalities listed under it plus the ones not
  listed: the listed ones are used and the rest is the explicit residual "Other ethnic nationalities (not listed
  separately)" = "Other ethnic nationalities" - sum of the listed ones (difference of published figures).
  The municipalities and the NUTS 3 regions keep the 2021 census (the register table is published by county only).
