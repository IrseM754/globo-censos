# Statistical Office of the Slovak Republic — population by municipality, 1 January 2025 (STATdata om7101rr)

- **Cube**: `om7101rr` "Počet obyvateľov podľa pohlavia - SR-oblasť-kraj-okres-obec, m-v (ročne)"
  (English: "Number of the Population by Sex - Municipalities (yearly)"), last data change 2026-03-31.
  Indicator U_OM_0055 "Stav trvale bývajúceho obyvateľstva na začiatku obdobia" (English: "Population as of the
  beginning of a given period"), i.e. the permanently resident population on 1 January; sex: total, males, females;
  years 1993-2025.
- **API**: open-data API of STATdata, https://statdata.statistics.sk/public/api/dc (no key): `GET /public/om7101rr/info` (metadata, saved as
  `om7101rr.info.json`) and `GET /opendata/cube/dataset/om7101rr/download?type=CSV&lang=SK` (zip: data CSV,
  `structure.csv`, `codelists/`).
- **Download date**: 2026-11-27
- **Licence**: open data of the Statistical Office of the Slovak Republic, Creative Commons Attribution 4.0
  (CC BY 4.0) — https://slovak.statistics.sk/wps/portal/ext/Databases/Open_data/ ("All information is subject to the
  license terms of the Creative Commons Attribution License (cc-by) 4.0"). Source to cite: Statistical Office of the
  Slovak Republic, STATdata.
- **Reference date**: 1 January 2025 (newest year of the cube; the start-of-year stock of the register-based
  population statistics, equal to the end of the previous year).
- **Territories**: `e_nuts15_code` = SK0 (country), NUTS 2, kraje, okresy, aggregates (`SK0422_0425` Košice I-IV,
  `URBN`/`RURN`) and the municipalities as SK0 + okres (3 characters) + the 6-digit municipality code, which is the
  GISCO LAU 2024 code `SK_<6 digits>`.
- **Files** (versioned; regenerate with `pipeline/download_susr_population.py`):
  - `om7101rr.info.json` — https://statdata.statistics.sk/public/api/dc/public/om7101rr/info (1567 bytes, SHA-256 1bfd4f4c3920c201abaec788a02826ed7237bb75caff5f6b8de733ee97c03bf9)
  - `om7101rr_SK.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7101rr/download?type=CSV&lang=SK (1203084 bytes, SHA-256 3bf84285ab68a5c5e5aec900891b7993e983f78ac19098f57b35720d6ec5c631)
- **Used for** (`pipeline/population_susr_slovakia.py`): total population of each municipality (LAU 2024) in the
  tooltip and panel (Phase 0c F2), never mixed with the map shares.
