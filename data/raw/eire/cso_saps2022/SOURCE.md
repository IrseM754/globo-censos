# CSO — Census 2022 Small Area Population Statistics (SAPS): place of birth, citizenship, ethnic or cultural background, religion (Central Statistics Office, Ireland)

- **Page**: https://www.cso.ie/en/census/census2022/census2022smallareapopulationstatistics/
- **URLs**:
  - https://www.cso.ie/en/media/csoie/census/census2022/SAPS_2022_CSOLEA270923.csv (SAPS by CSO local electoral area (LEA), incl. a row for the State)
  - https://www.cso.ie/en/media/csoie/census/census2022/SAPS_2022_nuts3270923.csv (SAPS by NUTS3 region, incl. a row for the State)
  - https://www.cso.ie/en/media/csoie/census/census2022/Glossary_Saps_2022_REVISED_21102024.xlsx (SAPS glossary: column code -> theme, table, description)
- **Download date**: 2026-11-20
- **Licence**: https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ ("Statistical information on this website is accessible free of charge and licensed under Creative Commons Attribution (CC BY 4.0)"). Source to cite: Central Statistics Office, Census of Population 2022, Small Area
  Population Statistics. Raw files versioned.
- **Reference year**: 2022 (census night 3 April 2022; usually resident population).
- **Layout**: CSV in Windows-1252, one row per area: `GUID`, `GEOGID` (LEA: 7-8 digit code = GISCO LAU 2024
  `IE_<code zero-padded to 8>`; NUTS3: NUTS code; the State: "Ireland"/"IE0"), `GEOGDESC`, then one column per SAPS
  cell. Columns used (labels from the glossary):
  - Theme 2 Table 1 "Usually resident population by place of birth and citizenship": `T2_1*BP` birthplace
    (Ireland, UK, Poland, India, Other EU27 (2020), Rest of world; total `T2_1TBP`) and `T2_1*C` citizenship
    (same groups + Not stated; total `T2_1TC`).
  - Theme 2 Table 2 "Usually resident population by ethnic or cultural background" `T2_2*` (White Irish, White
    Irish Traveller, Other White, Black or Black Irish, Asian or Asian Irish, Other, Not stated; total `T2_2T`).
  - Theme 2 Table 4 "Population by religion" `T2_4*` (Catholic, Other religion, No religion, Not stated; total
    `T2_4T`).
- **Files**:
  - `SAPS_2022_CSOLEA270923.csv` (610524 bytes, SHA-256 5a26e2f6e41c6642906b763d78834030c792b1f809f20cecd9a22e24f791720a)
  - `SAPS_2022_nuts3270923.csv` (50353 bytes, SHA-256 b73771e06f0f914600e55e40a234652d889b600f187afb690eeeccd12fc24370)
  - `Glossary_Saps_2022_REVISED_21102024.xlsx` (35052 bytes, SHA-256 014a3c74a538bfc41fd4f522d3dd6b355c01e5b192fdb76d40f52086cc042b5d)
- Transform: `pipeline/transform_cso_ireland.py`.
