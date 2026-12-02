# ČSÚ — Population and Housing Census 2011 (SLDB 2011), open data: selected data on the population (timeline)

- **Page**: https://csu.gov.cz/otevrena_data_pro_vysledky_scitani_lidu_domu_a_bytu_2011_sldb_2011 ("Výsledky sčítání lidu, domů a bytů 2011 (SLDB 2011)", open data; the page is saved as
  `page.html`).
- **URLs**:
  - https://csu.gov.cz/otevrena_data_pro_vysledky_scitani_lidu_domu_a_bytu_2011_sldb_2011
  - https://csu.gov.cz/docs/107516/b35af9e5-687a-e876-d2cb-99ab7de4d54d/sldb_obyvatelstvo.zip
  - https://csu.gov.cz/docs/107516/46016b3c-55da-cbb5-55e1-34cf511d84ce/sldb2011_vou.xls
  - https://csu.gov.cz/docs/107516/5c3588a7-fe61-7e10-7eb2-6ccb3c06e644/sldb2011_vou.pdf
  - https://csu.gov.cz/docs/107516/55859845-7a0c-356f-d15d-63f80c2b5cc3/SLDB_OBYVATELSTVO.htm
- **Download date**: 2026-12-02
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
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_czso_census2011_timeline.py`.
- **Files** (SHA-256):
  - `page.html` (69569 bytes) — a436be642b28ac6a3af00fa0d4e08bc86b5aef98dc7eac48bbad80632b7485b3
  - `sldb_obyvatelstvo.zip` (1613331 bytes) — cbf402721c0d59c7d368f0aab2d755ba9b3ba5985565971be05551c717ed27cf
  - `sldb2011_vou.xls` (108032 bytes) — 27e29c903a7c7dcb40159e2682d44183a339bceea83c7dfbb539db45fde7441d
  - `sldb2011_vou.pdf` (120953 bytes) — 6d5f76d0207ffa9c683858bafba57f00125b0e2e14001b160fdc345d2402ce5b
  - `SLDB_OBYVATELSTVO.htm` (146929 bytes) — 62f7dac75dc6a6fe29489091c2342bfc4f2db0dc2aaf88d8f1429dbe21442e8a
