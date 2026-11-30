# ONS Annual Population Survey via Nomis (NM_17_5): UK-born / UK-national shares by local authority

- **URL**: https://www.nomisweb.co.uk/api/v01/dataset/NM_17_5.data.csv?geography=TYPE424&date=latest&measures=20599%2C21001%2C21002%2C21003&select=date_name%2Cgeography_code%2Cgeography_name%2Cvariable%2Cvariable_name%2Cmeasures%2Cmeasures_name%2Cobs_value%2Cobs_status%2Cobs_status_name&variable=861%2C862%2C863%2C864%2C881%2C882%2C883%2C884 and https://www.nomisweb.co.uk/api/v01/dataset/NM_17_5.data.csv?geography=TYPE424&date=latest&measures=20599%2C21001%2C21002%2C21003&select=date_name%2Cgeography_code%2Cgeography_name%2Cvariable%2Cvariable_name%2Cmeasures%2Cmeasures_name%2Cobs_value%2Cobs_status%2Cobs_status_name&variable=557%2C794%2C795%2C796%2C797%2C798
  (dataset page: https://www.nomisweb.co.uk/datasets/apsnew)
- **Download date**: 2026-11-30
- **Licence**: Open Government Licence v3.0; source: Office for National Statistics, Annual Population Survey,
  via Nomis.
- **Reference period**: Jul 2025-Jun 2026 (rolling 12-month APS estimate; survey with sampling error, 95 % confidence
  intervals included as the «Confidence» measure).
- **Geography**: local authorities, district / unitary as of April 2023 (Nomis TYPE424) — 350 areas.
- **Variables** (published categories, adding up to 100 % within each group): 861 white UK born, 862 white not
  UK born, 863 ethnic minority UK born, 864 ethnic minority not UK born; 881 white UK national, 882 white not
  UK national, 883 ethnic minority UK national, 884 ethnic minority not UK national.
- **Ethnic group, aged 16+** (Q83 = A): 557 % of white - aged 16+, 794 mixed ethnic group, 795 Indian,
  796 Pakistani/Bangladeshi, 797 Black or Black British, 798 other ethnic group ("Percentage of population aged
  16+ who are ..."); the six add up to 100 % where none is suppressed.
- **Measures**: Variable (percentage), Numerator, Denominator (persons, rounded by ONS), Confidence.
- **Context** (what was searched, 2026-11-26): ONS stopped its APS estimates by individual country of birth and
  nationality after the year to June 2021 (FOI-2025-2614); the 2024 ad hoc table 3063 is UK-wide only; the
  admin-based country-of-birth research update (10 Nov 2026) is for 2021 and "not official statistics".
- **Files**:
  - `nm_17_5_birth_nationality_jul_2025_jun_2026.csv` (1816608 bytes, SHA-256 01a738ce0d838f3ec175d0c704b553fbb57cba1caaa521bf091a052cbe0eaddb)
  - `nm_17_5_ethnicity_jul_2025_jun_2026.csv` (1504556 bytes, SHA-256 a8610e6fb3cfc88a0df7637ddb555b6bf878237aac6c75802b147e07372f55ea)
- **Reproduce**: `pipeline/download_nomis_aps_birth_nationality.py`.
