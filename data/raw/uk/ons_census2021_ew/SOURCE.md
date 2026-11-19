# ONS — Census 2021 (England and Wales) topic summaries: ethnic group, religion, main language, country of birth, passports held (via Nomis)

- **Page**: https://www.nomisweb.co.uk/sources/census_2021_ts (Census 2021 topic summaries, Office for National
  Statistics, served by Nomis); API documentation https://www.nomisweb.co.uk/api/v01/help
- **URLs**:
  - TS021 Ethnic group, local authorities: district / unitary (as of April 2023): https://www.nomisweb.co.uk/api/v01/dataset/NM_2041_1.data.csv?date=latest&geography=TYPE424&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS021 Ethnic group, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_2041_1.data.csv?date=latest&geography=TYPE480&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS021 Ethnic group, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_2041_1.data.csv?date=latest&geography=TYPE499&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS030 Religion, local authorities: district / unitary (as of April 2023): https://www.nomisweb.co.uk/api/v01/dataset/NM_2049_1.data.csv?date=latest&geography=TYPE424&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS030 Religion, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_2049_1.data.csv?date=latest&geography=TYPE480&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS030 Religion, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_2049_1.data.csv?date=latest&geography=TYPE499&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS024 Main language (detailed), local authorities: district / unitary (as of April 2023): https://www.nomisweb.co.uk/api/v01/dataset/NM_2043_1.data.csv?date=latest&geography=TYPE424&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS024 Main language (detailed), regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_2043_1.data.csv?date=latest&geography=TYPE480&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS024 Main language (detailed), countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_2043_1.data.csv?date=latest&geography=TYPE499&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS004 Country of birth, local authorities: district / unitary (as of April 2023): https://www.nomisweb.co.uk/api/v01/dataset/NM_2024_1.data.csv?date=latest&geography=TYPE424&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS004 Country of birth, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_2024_1.data.csv?date=latest&geography=TYPE480&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS004 Country of birth, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_2024_1.data.csv?date=latest&geography=TYPE499&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS005 Passports held, local authorities: district / unitary (as of April 2023): https://www.nomisweb.co.uk/api/v01/dataset/NM_2025_1.data.csv?date=latest&geography=TYPE424&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS005 Passports held, regions: https://www.nomisweb.co.uk/api/v01/dataset/NM_2025_1.data.csv?date=latest&geography=TYPE480&measures=20100 (pages of 25000 rows, `&recordoffset=`)
  - TS005 Passports held, countries: https://www.nomisweb.co.uk/api/v01/dataset/NM_2025_1.data.csv?date=latest&geography=TYPE499&measures=20100 (pages of 25000 rows, `&recordoffset=`)
- **Download date**: 2026-11-20
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/);
  Nomis marks every value "F — Free (free for publication)". Source to cite: Office for National Statistics,
  Census 2021, via Nomis. Raw files **not versioned** (~18 MB of verbose CSV); regenerate with the script.
- **Reference year**: 2021 (census day 21 March 2021; usual residents).
- **Layout**: Nomis CSV, one row per geography × category; `GEOGRAPHY_CODE` = ONS GSS code (E06/E07/E08/E09/W06
  local authorities as of April 2023; E12 regions; K04000001 England and Wales, E92000001 England, W92000004
  Wales); category columns `C2021_*_NAME` (first category = "Total: All usual residents"), `OBS_VALUE` = count.
  ONS applies cell key perturbation, so categories may not add up exactly to the total.
- **Files**:
  - `TS021_TYPE424.csv` (2723839 bytes, SHA-256 f46c58da0d796ab6ba1b0ade442ee84a07a12139ea8ea069e6436efbc6adce8c)
  - `TS021_TYPE480.csv` (73125 bytes, SHA-256 380873e3257f7513446a946c33241443a61d6bf5dace397a4ec5517ac3d41b2a)
  - `TS021_TYPE499.csv` (22252 bytes, SHA-256 d770d562fba822b694119eca2e52cb34ae9c08dac843140f1a64119f638094e5)
  - `TS030_TYPE424.csv` (965250 bytes, SHA-256 de17cc8648465af04cc518d4858cf80a085a0771645b743dda90c3aa29ba7539)
  - `TS030_TYPE480.csv` (25583 bytes, SHA-256 621bf30640dc87d6a648702d673d2edabc604933b31da576df88345c89ce579e)
  - `TS030_TYPE499.csv` (8023 bytes, SHA-256 27cb0d0f10d89aa509e064072fd0a8983f912c885923ae9b85e94fbdd8033bfd)
  - `TS024_TYPE424.csv` (11786579 bytes, SHA-256 81ce9c2ea5d37337f99e01f27cfddf90e0613fa01e80d4f9d8d251ea8a2374fa)
  - `TS024_TYPE480.csv` (315579 bytes, SHA-256 c1e5a34fcf06d7f8bf72dc6df6e42db6ab7dd86f158008397d5fb2ba8a7ac54a)
  - `TS024_TYPE499.csv` (95159 bytes, SHA-256 89eead63bbb5a41de2ba1a695436fbcecd88a536938d1d040dc4e495cb54b0b7)
  - `TS004_TYPE424.csv` (1487167 bytes, SHA-256 129bbb10eb6cab7e8a088e77de79064b94a9689a5831b651dc02dc045e5f9a87)
  - `TS004_TYPE480.csv` (39883 bytes, SHA-256 2a8abf3b677bf65012d1549bbc0a5d4808ae594fd26ad3cafcf984afcf797fcd)
  - `TS004_TYPE499.csv` (12288 bytes, SHA-256 3b2f811840aed0f2a829fae47a33f80314ea7435a943b7ee76739f622ff88773)
  - `TS005_TYPE424.csv` (3703751 bytes, SHA-256 d76a34824081ced937ecd668a896f52fff1d391d72c4cde9f695513eafc96baa)
  - `TS005_TYPE480.csv` (98921 bytes, SHA-256 0188b4e113f6e5b3ae934f181f79bfd30641bc2bc89a281f9863cdb96e4a79ce)
  - `TS005_TYPE499.csv` (30094 bytes, SHA-256 f3c69d93f10670d759799cd4232fb7f17c56ae8d94420e062ab4387f90783f95)
- Transform: pending the UK geometry decision (QUESTIONS.md Q25).
