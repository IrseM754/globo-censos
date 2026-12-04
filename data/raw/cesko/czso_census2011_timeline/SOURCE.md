# ČSÚ — Population and Housing Census 2011 (SLDB 2011), open data: selected data on the population (timeline)

- **Page**: https://csu.gov.cz/otevrena_data_pro_vysledky_scitani_lidu_domu_a_bytu_2011_sldb_2011 ("Výsledky sčítání lidu, domů a bytů 2011 (SLDB 2011)", open data; the page is saved as
  `page.html`).
- **URLs**:
  - https://csu.gov.cz/otevrena_data_pro_vysledky_scitani_lidu_domu_a_bytu_2011_sldb_2011
  - https://csu.gov.cz/docs/107516/b35af9e5-687a-e876-d2cb-99ab7de4d54d/sldb_obyvatelstvo.zip
  - https://csu.gov.cz/docs/107516/46016b3c-55da-cbb5-55e1-34cf511d84ce/sldb2011_vou.xls
  - https://csu.gov.cz/docs/107516/5c3588a7-fe61-7e10-7eb2-6ccb3c06e644/sldb2011_vou.pdf
  - https://csu.gov.cz/docs/107516/55859845-7a0c-356f-d15d-63f80c2b5cc3/SLDB_OBYVATELSTVO.htm
  - https://csu.gov.cz/docs/107839/01742dd2-5f9b-210d-16b8-428bb00acb92/7000CZ010_OBKR614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/dc98d31b-c565-b625-85c7-85af99d0eb41/7000cz020_obkr614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/a202c8d0-2468-5c4b-c869-21d0911f15eb/7000cz031_obkr614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/6bde975e-202d-9364-3ca4-50884bbbf8d1/7000cz032_obkr614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/09ff7faa-6f55-3493-4d00-48fd0039ab12/7000cz041_obkr614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/ca212c00-634b-76db-e627-277c9a3b899e/7000cz042_obkr614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/b1f57d1e-adf0-260e-aa26-5d7c03853285/19444955%207000CZ051_OBKR614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/3fc127b1-18b6-6635-6d34-4a5586121990/19445537%207000CZ052_OBKR614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/90f58b42-e6e7-2520-65aa-640e130407fd/19445983%207000CZ053_OBKR614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/a792f6d1-78fc-34fd-1e5e-0a4105976d2a/19904951%207000CZ063_OBKR614.xls?version=1.0
  - https://csu.gov.cz/docs/107540/88ea5afb-f0af-2d65-a406-9e77d30a6d77/7000CZ064_OBKR614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/7dd2bfcf-eafa-83f2-f88a-40e175338557/19447787%207000CZ071_OBKR614.xls?version=1.0
  - https://csu.gov.cz/docs/107516/313913c1-aaaa-98a8-3df9-3a306b5eb65e/19905755%207000CZ072_OBKR614.xls?version=1.0
  - https://csu.gov.cz/docs/107815/e7a5590a-116b-62d4-4fb5-c7d8e006f955/7000CZ080_OBKR614.xls?version=1.0
- **Download date**: 2026-12-04
- **Licence**: https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu (ČSÚ terms of use: free re-use with the source cited). Source to cite: Czech Statistical
  Office (ČSÚ), Population and Housing Census 2011.
- **Reference date**: 26 March 2011 (census moment; usual residence), territorial structure of that date.
- **Layout**: `sldb_obyvatelstvo.zip` holds one CSV (one row per territory: `typuz_naz`, `nazev`, `uzcis` = code
  list — 97 state, 100 kraj, 101 okres, 43 municipality, 44 city district, 65 SO ORP, 72 SO HMP — `uzkod`, and one
  column per indicator `VSExxxx`); indicator meanings in `sldb2011_vou.xls` / `.pdf` and `SLDB_OBYVATELSTVO.htm`.
  Used here: VSE4111 (population), VSE41x1 (nationality: Czech, Moravian, Silesian, Slovak, German, Polish, Roma,
  Ukrainian, Vietnamese, not stated), VSE5111 and VSE51x1 (religion: believers not affiliated / affiliated with a
  church or religious society, of whom Roman Catholic, Czechoslovak Hussite, Evangelical Church of Czech Brethren,
  Jehovah's Witnesses, Orthodox; no religious belief; not stated).
- **Tab. 614 by kraj** (`tab614_<NUTS 3 code>.xls`, one per kraj, from the regional volumes "Obyvatelstvo, domy,
  byty a domácnosti podle Sčítání lidu, domů a bytů 2011", https://csu.gov.cz/produkty/07000-12-n_2012-02 … -15):
  population by age and by nationality, mother tongue, religion, education and citizenship; block "1. Muži a ženy
  celkem", column "Obyvatelstvo celkem". Used for the mother tongue (26 languages and sign language listed under
  "z toho", persons with two mother tongues, not stated) and for the citizenship by country (Czech Republic, the
  other EU countries, the countries listed under each group of other countries, dual citizenship, stateless, not
  stated).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_czso_census2011_timeline.py`.
- **Files** (SHA-256):
  - `page.html` (70172 bytes) — cde5863467db0f127e84e092128672af74c4fd915fff171c15d043eafbafd5f8
  - `sldb_obyvatelstvo.zip` (1613331 bytes) — cbf402721c0d59c7d368f0aab2d755ba9b3ba5985565971be05551c717ed27cf
  - `sldb2011_vou.xls` (108032 bytes) — 27e29c903a7c7dcb40159e2682d44183a339bceea83c7dfbb539db45fde7441d
  - `sldb2011_vou.pdf` (120953 bytes) — 6d5f76d0207ffa9c683858bafba57f00125b0e2e14001b160fdc345d2402ce5b
  - `SLDB_OBYVATELSTVO.htm` (146929 bytes) — 62f7dac75dc6a6fe29489091c2342bfc4f2db0dc2aaf88d8f1429dbe21442e8a
  - `tab614_CZ010.xls` (172544 bytes) — aecbca80a3015e69add1a2864e3311fb26f950c362e48a8ba40851229a7eef18
  - `tab614_CZ020.xls` (180736 bytes) — 1c830506804882441b14e45f2f505756f9aa89f6e0817a04d483c3acba266049
  - `tab614_CZ031.xls` (189440 bytes) — 9909f89085a67f99060ccd6c29b77716037a36a9354c22371a4e5fe229321def
  - `tab614_CZ032.xls` (189952 bytes) — 91972a5c5d9b8e4bf568bf1799ec3264b8dd8c673fb48bfb3663597a3a56cd06
  - `tab614_CZ041.xls` (191488 bytes) — 80f9df4ebece4368610caac0753c690255f3ff63e26fc02d0c27381bbba4982b
  - `tab614_CZ042.xls` (186880 bytes) — 28dcc002577734108c3eb4a1fb0d44ced7221a7b05f72aaf9c104ffbb0713b47
  - `tab614_CZ051.xls` (189952 bytes) — 6a1bb715950719def68b2a0a509bb8cdc443b33b242358341e478b00923b5e04
  - `tab614_CZ052.xls` (189952 bytes) — e1bb6e9f3ad2d54124a174f2c7398c68dea0153f3cd370c58577c73c0a610d94
  - `tab614_CZ053.xls` (191488 bytes) — 8ef28ec9d83f8bf25a1e1cde885ed0c5446a12229b5bf6f3fa79ad1bfe7b8601
  - `tab614_CZ063.xls` (194048 bytes) — ad3f875924a98d861632e2f1a90cd57a355d49015bebd3f8dca512add16108c3
  - `tab614_CZ064.xls` (180736 bytes) — db28527b38db31649393002b2e05bd3e6976b514c86715659d1dc1d1fbc26b0a
  - `tab614_CZ071.xls` (188928 bytes) — c81bfcb0e2299a35587c670de72ec42f4a12c865975640e11c3bb482c2eba7d7
  - `tab614_CZ072.xls` (191488 bytes) — e13ac1c52fab597907e39a237a7c13d81b4e022ab3f20c417bbf0cfa03617fa7
  - `tab614_CZ080.xls` (184320 bytes) — 924ef346629855130753dca08dce0704ad554605870c190196e011cdd1bceb87
