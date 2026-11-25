# SURS — population by country of citizenship, 1 January 2025 (SiStat 05E1008S)

- **Table**: 05E1008S "Population by country of citizenship, 5-year age groups and sex, Slovenia, annually"
  (Slovenian: "Prebivalstvo po državi državljanstva, 5-letnih starostnih skupinah in spolu, Slovenija, letno").
- **API**: SURS SiStat PxWeb v1, https://pxweb.stat.si/SiStatData/api/v1/{en|sl}/Data/05E1008S.px; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2).
- **Download date**: 2026-11-25
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference date**: 1 January 2025 (table note: "As of 1. 1."; annual population statistics of SURS, based on
  the Central Population Register). Shown as "population register, 1 Jan 2025" (QUESTIONS.md Q11, Q48), never as
  a census.
- **Extract**: latest year only, sex = "Sex - TOTAL", age = "Age - TOTAL", every country of citizenship ("Only
  countries whose citizens are among the population of Slovenia are shown", table note) and the continent subtotals.
- **Files** (versioned; regenerate with `pipeline/download_surs_register.py`):
  - `05E1008S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1008S.px (4526 bytes, SHA-256 b7eb1f74e74708d42e2a89a922ee1076c855287884098ab8bff749e0da63aead)
  - `05E1008S.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1008S.px (POST, json-stat2) (6597 bytes, SHA-256 f80084e1c4ba20d5568f50d2c3a123ea8c3574f00623010b6f8a64273afd6018)
  - `05E1008S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1008S.px (4606 bytes, SHA-256 f227cc289289acbac02f1ca22c54dcea7f56442bf8c7eef67155112aa11ee0c8)
  - `05E1008S.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1008S.px (POST, json-stat2) (6710 bytes, SHA-256 b1880debe3588428e2b4b159ddfdfaa04028bf6c61176f7d130b0abe5d434a71)
- **Variable used** (transform: `pipeline/transform_surs_slovenia_register.py`): country of citizenship ->
  `citizenship_country`, whole country (NUTS 0 SI). The continent subtotals (codes 1000-6000) are not categories;
  the countries add up exactly to the total (checked).
