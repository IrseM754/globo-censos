# Statistical Office of the Slovak Republic — Population and Housing Censuses 2001 and 2011 (SODB 2001, SODB 2011): ethnicity, mother tongue, religion, citizenship (timeline)

- **Cubes** (STATdata, section "Obyvateľstvo > Sčítanie obyvateľov, domov a bytov > Obyvateľstvo"; censuses 1980,
  1991, 2001, 2011 and 2021; only 2001 and 2011 are used):
  - `om7804rr` "SODB - Obyvateľstvo podľa pohlavia, vekových skupín (0 – 14, 15 – 64, 65+) a materinského jazyka" (English: "CENSUS - Population by sex, age groups (0 – 14, 15 – 64, 65+) and mother tongue"), last data change 2026-06-30.
  - `om7805rr` "SODB - Obyvateľstvo podľa pohlavia, vekových skupín (0 – 14, 15 – 64, 65+) a náboženského vyznania" (English: "CENSUS - Population by sex, age groups (0 – 14, 15 – 64, 65+) and religion"), last data change 2026-06-30.
  - `om7806rr` "SODB - Obyvateľstvo podľa pohlavia, vekových skupín (0 – 14, 15 – 64, 65+) a národnosti" (English: "CENSUS - Population by sex, age groups (0 – 14, 15 – 64, 65+) and nationality"), last data change 2026-06-30.
  - `om7807rr` "SODB - Obyvateľstvo podľa pohlavia, vekových skupín (0 – 14, 15 – 64, 65+) a štátnej príslušnosti" (English: "CENSUS - Population by sex, age groups (0 – 14, 15 – 64, 65+) and citizenship"), last data change 2026-06-30.
  Indicator U_OM_0103 "Stav obyvateľstva k rozhodujúcemu okamihu sčítania" (English: "Permanently living population
  on date of cenzus"); dimensions sex, age group (0-14, 15-64, 65+, unknown), the category, territory, year.
- **API**: open-data API of STATdata, https://statdata.statistics.sk/public/api/dc (no key): `GET /public/<cube>/info` (metadata, saved as
  `<cube>.info.json`), `GET /public/notes/<cube>` (cube notes, saved as `<cube>.notes.json`) and
  `GET /opendata/cube/dataset/<cube>/download?type=CSV&lang=SK` (zip: data CSV, `structure.csv`, `codelists/` with
  Slovak and English labels).
- **Reference dates**: page https://www.scitanie.sk/o-scitani/historia-scitania-v-sr-1918-2021 ("História sčítania v SR 1918 - 2021", saved as `history.html`): decisive
  moment of the 2001 census 26 May 2001; the 2011 census was taken as of 21 May 2011. Population with permanent
  residence in Slovakia.
- **Territorial structure** (cube notes): areas (NUTS 2), kraje and okresy in the current administrative division
  (valid since 1996); municipalities in the division valid in the year of each census; military district Valaškovce
  left out (no population).
- **Download date**: 2026-12-02
- **Licence**: open data of the Statistical Office of the Slovak Republic, Creative Commons Attribution 4.0
  (CC BY 4.0) — https://slovak.statistics.sk/wps/portal/ext/Databases/Open_data/ ("All information is subject to the
  license terms of the Creative Commons Attribution License (cc-by) 4.0"). Source to cite: Statistical Office of the
  Slovak Republic, Population and Housing Censuses 2001 and 2011 (STATdata).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_susr_slovakia_census_timeline.py`.
- **Files** (regenerate with `pipeline/download_susr_slovakia_census_timeline.py`):
  - `om7804rr.info.json` — https://statdata.statistics.sk/public/api/dc/public/om7804rr/info (1999 bytes, SHA-256 82c5074d3d78d0b3ac314cf2a14812c0b21da978f8744ad5788e913c79b7ec03)
  - `om7804rr.notes.json` — https://statdata.statistics.sk/public/api/dc/public/notes/om7804rr (1634 bytes, SHA-256 27a525309b1b04c274b1112a7217b9cf875e622d3aa7b24bc7ac7c129184deac)
  - `om7804rr_SK.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7804rr/download?type=CSV&lang=SK (2491192 bytes, SHA-256 43d7c2c2e941bd835e4dc7f6a1431f09b09fd66644fa1a5acae48d0889bc556b)
  - `om7805rr.info.json` — https://statdata.statistics.sk/public/api/dc/public/om7805rr/info (2034 bytes, SHA-256 1fd59ecb55d0d7be79d3818009cb5b299edca4cd7540e04534a3d5f05a9339a5)
  - `om7805rr.notes.json` — https://statdata.statistics.sk/public/api/dc/public/notes/om7805rr (1764 bytes, SHA-256 8acf852cc1d2c4e9be899c74e61a5207380230fcac971e5e6d011e9d8d7c9c89)
  - `om7805rr_SK.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7805rr/download?type=CSV&lang=SK (2459894 bytes, SHA-256 9f2b01d819460bb9a766c7daa76fa1e5d71817753fbcfd5ced53ead2f9a9d3de)
  - `om7806rr.info.json` — https://statdata.statistics.sk/public/api/dc/public/om7806rr/info (1997 bytes, SHA-256 42844d74b59a4f9f70dea8b59d8e4038512efc31ab5ac7f9f4b392046244acc6)
  - `om7806rr.notes.json` — https://statdata.statistics.sk/public/api/dc/public/notes/om7806rr (1784 bytes, SHA-256 5432f6e1204dc3267472037de8917fe4b9fda9e99501711a5488048393a70cc0)
  - `om7806rr_SK.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7806rr/download?type=CSV&lang=SK (3195049 bytes, SHA-256 582401af7fe697e8cebc5ad84fd2be5fdd9b2dd2aad723e59c82f1eae080cc3b)
  - `om7807rr.info.json` — https://statdata.statistics.sk/public/api/dc/public/om7807rr/info (1996 bytes, SHA-256 c10c3b9bd839dde8a065730d11029248f5f669297a9d41bd86807db1d02d1748)
  - `om7807rr.notes.json` — https://statdata.statistics.sk/public/api/dc/public/notes/om7807rr (2499 bytes, SHA-256 7d4004d9084576515ec638d94859ddb6b8b1d09a616b355fb46e1674d54f5472)
  - `om7807rr_SK.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7807rr/download?type=CSV&lang=SK (1664034 bytes, SHA-256 f38e823e7e154e92be8b9098fdd5a5395b11e4679f8245a0e0b5695e6b907d40)
  - `history.html` — https://www.scitanie.sk/o-scitani/historia-scitania-v-sr-1918-2021 (36099 bytes, SHA-256 bd69ba828a22d8307a2848d0c244c16d27d0c8d994d9192b5f30a11970c5d3c9)
