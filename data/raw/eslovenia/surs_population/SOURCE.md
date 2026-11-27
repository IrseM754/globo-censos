# SURS — population by municipality, 2026H2 (SiStat 05C4004S)

- **Table**: 05C4004S "Population by large and 5-year age groups and sex, municipalities, Slovenia, half-yearly"
  (Slovenian: "Prebivalstvo po velikih in petletnih starostnih skupinah in spolu, občine, Slovenija, polletno").
- **API**: SURS SiStat PxWeb v1, https://pxweb.stat.si/SiStatData/api/v1/{en|sl}/Data/05C4004S.px; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2).
- **Download date**: 2026-11-27
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference date**: half-year 2026H2 (table note: "H1 as of 1. 1., H2 as of 1. 7."), i.e. 1 July 2026; population
  statistics of SURS based on the Central Population Register (statistical definition of population since 2008).
- **Extract**: latest half-year only, sex = "Sex - TOTAL", age = "Age - TOTAL", Slovenia and all municipalities
  (codes = the SURS municipality codes, the same as GISCO LAU 2024 `SI_<code>`).
- **Files** (versioned; regenerate with `pipeline/download_surs_population.py`):
  - `05C4004S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05C4004S.px (5867 bytes, SHA-256 c5e04f24696a78959a21dd9b77e79ada6235eea943a3a8e1ab87b10629707d34)
  - `05C4004S.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05C4004S.px (POST, json-stat2) (7960 bytes, SHA-256 21fc7d7d30cec4d637ec0cfe5bc41db13537d0f41f3014e564cae7434ea78160)
  - `05C4004S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (5826 bytes, SHA-256 b4132d786d02b35eb64250bdf4d431e8e29204c82fe7bc6af5270b2821c20db0)
  - `05C4004S.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2) (7955 bytes, SHA-256 27cedbee9ac0916deaa51267e1159d32427f070130e0898839bcb4219e2c105e)
- **Used for** (`pipeline/population_surs_slovenia.py`): total population of Slovenia (NUTS 0) and of each
  municipality (LAU 2024), shown in the tooltip and panel (Phase 0c F2), never mixed with the map shares.
