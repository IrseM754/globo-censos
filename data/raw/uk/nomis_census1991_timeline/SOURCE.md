# 1991 Census (Great Britain): ethnic group, country of birth (via Nomis)

- **Page**: https://www.nomisweb.co.uk/sources/census_1991 (1991 Census datasets "Ethnic Group", NM_520_1, and
  "Country of Birth", NM_583_1, served by Nomis for the Office for National Statistics; the 1991 Census was taken
  by OPCS in England and Wales and by the General Register Office for Scotland); API documentation
  https://www.nomisweb.co.uk/api/v01/help
- **URLs**:
  - Ethnic Group, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_520_1.data.csv?date=latest&geography=2092957698TYPE499&measures=20100&select=date,geography_code,geography_name,cell,cell_name,measures,obs_value,obs_status_name,record_offset,record_count
  - Ethnic Group, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_520_1.data.csv?date=latest&geography=2092957698TYPE480&measures=20100&select=date,geography_code,geography_name,cell,cell_name,measures,obs_value,obs_status_name,record_offset,record_count
  - Ethnic Group category codelist: https://www.nomisweb.co.uk/api/v01/dataset/NM_520_1/cell.def.sdmx.json
  - Ethnic Group dataset definition: https://www.nomisweb.co.uk/api/v01/dataset/NM_520_1.def.sdmx.json
  - Country of Birth, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_583_1.data.csv?date=latest&geography=2092957698TYPE499&measures=20100&select=date,geography_code,geography_name,c_cob,c_cob_name,measures,obs_value,obs_status_name,record_offset,record_count
  - Country of Birth, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_583_1.data.csv?date=latest&geography=2092957698TYPE480&measures=20100&select=date,geography_code,geography_name,c_cob,c_cob_name,measures,obs_value,obs_status_name,record_offset,record_count
  - Country of Birth category codelist: https://www.nomisweb.co.uk/api/v01/dataset/NM_583_1/c_cob.def.sdmx.json
  - Country of Birth dataset definition: https://www.nomisweb.co.uk/api/v01/dataset/NM_583_1.def.sdmx.json
- **Download date**: 2026-12-03
- **Licence**: Open Government Licence v3.0 (Nomis: free for publication). Source to cite: Office for National
  Statistics, 1991 Census, via Nomis (Crown copyright). Raw files versioned.
- **Reference date**: census day 21 April 1991 (all residents).
- **Layout**: Nomis CSV (selected columns), one row per geography x cell; `GEOGRAPHY_CODE` = GSS code of the country
  or region; `<DIM>` / `<DIM>_NAME` = category code and label as published (code 0 = the total); `OBS_VALUE` =
  count. Ethnic group: code 100 = the three published sub-totals (Black, Asian, Chinese/Other), code 11 = "Born in
  Ireland" (a count of its own, not one of the ethnic groups). The two datasets publish different totals (the
  country-of-birth one is lower), as served by Nomis. `codelist_<dim>.json`: Nomis SDMX codelist;
  `definition_<dataset>.json`: dataset definition.
- **Coverage**: Great Britain (England, Wales, Scotland). Northern Ireland is not in these datasets.
- **Use**: figures of the last census before 2001 for the timeline (QUESTIONS.md Q125, Q84); transform:
  `pipeline/transform_nomis_census1991_timeline.py`.
- **Files**:
  - `ethnic_group_TYPE499.csv` (6622 bytes, SHA-256 0dabbba851d6eef6a3258d91bf318c1e65b1a534d96dd99b0434504bd2afc9b1)
  - `ethnic_group_TYPE480.csv` (14599 bytes, SHA-256 4e0d0fcce3861fd8ac390c360df80f12f79a61fed5ba37d3eeef77a0d467b1e1)
  - `codelist_cell.json` (6056 bytes, SHA-256 0a8245cdd5714106b486efaec5c3e16343aa40b095e09a07b5e5e91b97bf8959)
  - `definition_NM_520_1.json` (2390 bytes, SHA-256 32b0bc7278d133fc263a8ff8e8dfd3e3dcd27dbc3741b68ebb660a23c57637c3)
  - `country_of_birth_TYPE499.csv` (11832 bytes, SHA-256 4d03df563053e7b0a2b5f480c53ddae470a8d165c200323cde03678917cf24a6)
  - `country_of_birth_TYPE480.csv` (25892 bytes, SHA-256 419a11c4ebdcf0ac135f2552e0302e6b6b1e691b0ff02ac713a0836ebcbb02c7)
  - `codelist_c_cob.json` (8630 bytes, SHA-256 81a68788f7ae4aa08eb2858e399e41fb53c6562f408503d2f8ebd80b115400b8)
  - `definition_NM_583_1.json` (2244 bytes, SHA-256 e3102a0d344c0fa4d30af3d48d77a6a74ed7b1625e7658bbfd53f14d779c8900)
