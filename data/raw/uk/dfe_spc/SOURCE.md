# Department for Education, school census (England): pupils by ethnicity and first language

- **Publication**: Schools, pupils and their characteristics, Academic year 2025/26 (https://explore-education-statistics.service.gov.uk/find-statistics/school-pupils-and-their-characteristics/2025-26),
  published 2026-06-04. Accredited official statistics.
- **Data file**: "Pupil characteristics - number of pupils by ethnicity and language" (`spc_pupils_ethnicity_and_language.csv`, file id `1933c1e0-75f6-4271-f79a-08deb4e064b9`), fetched as the release zip
  https://content.explore-education-statistics.service.gov.uk/api/releases/3169400e-e208-4e6c-be15-77f49efcb9c0/files?fileIds=1933c1e0-75f6-4271-f79a-08deb4e064b9
  (zip: 4844094 bytes, SHA-256 bb31b5585274c1dce88b260d62898a16e4cdc36539c5d8562967a2ba4560bff5).
- **Download date**: 2026-11-30
- **Licence**: Open Government Licence v3.0 (stated in the data guidance); source: Department for Education.
- **Reference date**: spring school census day, January 2026 (academic year 2025/26).
- **Coverage**: pupils in state-funded nursery, primary, secondary, special and alternative provision schools and
  non-maintained special schools in England. Independent and hospital schools are **not** included (their census
  has no pupil characteristics). Pupils of all ages on roll (since 2017/18).
- **Geography**: `new_la_code` = upper-tier local authorities (unitary authorities, metropolitan districts, London
  boroughs and the 21 two-tier counties, E10...). Counties are not areas of the UKLAD2023 geometry (their districts
  are): the transform leaves them out, never spreading a county figure over its districts.
- **Kept** (extract): academic year 2025/26, geographic levels Local authority, Regional and National, all school types
  ("Total" and each phase), every ethnicity x first language row. Headcounts and percentages as published; no
  suppression applied by DfE ("x" not applicable, "z" unknown).
- **Files**:
  - `spc_pupils_ethnicity_and_language_2026.csv` (3715599 bytes, SHA-256 7909996f950323b9d71e04af708cbeefb19222dd7f1d7df7fa9c641eb2851824)
  - `data-guidance.txt` (as in the zip)
- **Reproduce**: `pipeline/download_dfe_school_census.py`; transform: `pipeline/transform_dfe_school_census.py`.
