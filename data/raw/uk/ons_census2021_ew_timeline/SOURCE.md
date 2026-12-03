# ONS — 2011 Census (England and Wales): ethnic group, religion, main language, country of birth (via Nomis)

- **Page**: https://www.nomisweb.co.uk/census/2011 (2011 Census key statistics and quick statistics, Office for
  National Statistics, served by Nomis); API documentation https://www.nomisweb.co.uk/api/v01/help
- **URLs**:
  - KS201EW Ethnic group, local authorities: district / unitary (prior to April 2015): https://www.nomisweb.co.uk/api/v01/dataset/NM_608_1.data.csv?date=latest&geography=2092957703TYPE464&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - KS201EW Ethnic group, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_608_1.data.csv?date=latest&geography=2092957703TYPE480&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - KS201EW Ethnic group, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_608_1.data.csv?date=latest&geography=2092957703TYPE499&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - KS209EW Religion, local authorities: district / unitary (prior to April 2015): https://www.nomisweb.co.uk/api/v01/dataset/NM_616_1.data.csv?date=latest&geography=2092957703TYPE464&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - KS209EW Religion, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_616_1.data.csv?date=latest&geography=2092957703TYPE480&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - KS209EW Religion, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_616_1.data.csv?date=latest&geography=2092957703TYPE499&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - QS204EW Main language (detailed), local authorities: district / unitary (prior to April 2015): https://www.nomisweb.co.uk/api/v01/dataset/NM_525_1.data.csv?date=latest&geography=2092957703TYPE464&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - QS204EW Main language (detailed), regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_525_1.data.csv?date=latest&geography=2092957703TYPE480&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - QS204EW Main language (detailed), countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_525_1.data.csv?date=latest&geography=2092957703TYPE499&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - KS204EW Country of birth, local authorities: district / unitary (prior to April 2015): https://www.nomisweb.co.uk/api/v01/dataset/NM_611_1.data.csv?date=latest&geography=2092957703TYPE464&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - KS204EW Country of birth, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_611_1.data.csv?date=latest&geography=2092957703TYPE480&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
  - KS204EW Country of birth, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_611_1.data.csv?date=latest&geography=2092957703TYPE499&rural_urban=0&measures=20100&select=date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count (pages of 25000 rows, `&recordoffset=`)
- **Download date**: 2026-12-03
- **Licence**: Open Government Licence v3.0; Nomis marks every value "F — Free (free for publication)". Source to
  cite: Office for National Statistics, 2011 Census, via Nomis. Raw files versioned.
- **Reference date**: census day 27 March 2011 (usual residents; main language: usual residents aged 3 and over).
- **Layout**: Nomis CSV (selected columns), one row per geography × cell; `GEOGRAPHY_CODE` = ONS GSS code of the
  2011 geography; `CELL_NAME` = category as published (first = the total), `OBS_VALUE` = count.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
  - `2011/KS201EW_TYPE464.csv` (762229 bytes, SHA-256 a490ef47c92072b08f76dd5b4419af531f0fef32db1c7a174c4492224bfdcb29)
  - `2011/KS201EW_TYPE480.csv` (21795 bytes, SHA-256 9268a988e8b915acb9d5f50b85085db392c6cf647d7b1a69c9bdc17a5dec9b99)
  - `2011/KS201EW_TYPE499.csv` (6477 bytes, SHA-256 a0259201d92cae6019161f8ec3b1ff9352b96d65e98be929a411ad3a7b73da9f)
  - `2011/KS209EW_TYPE464.csv` (265534 bytes, SHA-256 825b5bfca384adf0295813377f432cfb2a06e94f2c2bb739d4a1e96a7539ae60)
  - `2011/KS209EW_TYPE480.csv` (7588 bytes, SHA-256 46ce4a7817373a41da2ca9db4db03e004583fcdd752406c353e54d013d623e31)
  - `2011/KS209EW_TYPE499.csv` (2302 bytes, SHA-256 0c964a6d953847b5f300bc5d89303cd3cd794c06258b2dc13d71e48a0f0a3370)
  - `2011/QS204EW_TYPE464.csv` (3372703 bytes, SHA-256 edd9d89eb1a34c18ce147f764331234612e9c7665af479f590f2f262ce150036)
  - `2011/QS204EW_TYPE480.csv` (95474 bytes, SHA-256 6de4487a2c0e00f9bb72152e3234f85afc61cdbb489fbe2ac5d813f4ae92d70d)
  - `2011/QS204EW_TYPE499.csv` (28273 bytes, SHA-256 106a67daec8a6a0c7f4c5a864fc484e3f737a7d4f8f44d2f86d4bbcf4bbc953b)
  - `2011/KS204EW_TYPE464.csv` (325243 bytes, SHA-256 3db2b9d2dfc443b9984b6d06f1bdcd430247796b8f7453d32b14f0f7c4b80576)
  - `2011/KS204EW_TYPE480.csv` (9271 bytes, SHA-256 4411f95da9ece119dc1cafc384766457c49af28f409fcb8989a5df4236594980)
  - `2011/KS204EW_TYPE499.csv` (2802 bytes, SHA-256 0addf7a0fef6e4b560e0393152026065d924941acf696d1e917dcd1e4586f8aa)
