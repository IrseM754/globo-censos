# SURS — Census 2002 (Statistical Office of the Republic of Slovenia, SiStat)

- **API**: https://pxweb.stat.si/SiStatData/api/v1/en/Data/<table>.px (PxWeb v1; metadata via GET, data via POST with all values selected, format json-stat2)
- **Download date**: 2026-11-19
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference year**: 2002 (Census 2002, reference date 31 March 2002). The 2011 and 2021 censuses were
  register-based and did not collect ethnic affiliation, religion or language.
- **Tables**:
  - `05W2209S`: ethnic affiliation (detailed), by statistical regions
  - `05W2210S`: religion (detailed), by statistical regions
  - `05W2207S`: mother tongue, by statistical regions
  - `05W2211S`: language of conversation in the family, by statistical regions
  - `05W1002S`: ethnic affiliation (Slovenes / others only), by municipalities (193, 2002)
  - `05W1006S`: religion, by municipalities (193, 2002)
  - `05W1007S`: mother tongue, by municipalities (193, 2002)
  - `0558601S`: population by sex and age groups (correspondence check only), by municipalities as of 1 January 2007 (211 incl. Slovenia), recalculated
  - `05C4004S`: population (correspondence check only), by municipalities (213, current), selection: total sex and age, 2010H1-2015H2
- **Geography**: statistical regions as of 2002 (12; names differ from today for Spodnjeposavska → Posavska and
  Notranjsko-kraška → Primorsko-notranjska, and some municipalities moved between regions in 2015, so 2002
  regions are not identical to NUTS2024 NUTS3); municipalities as of 2002 (193).
- **Use** (`pipeline/transform_surs_slovenia.py` -> `data/processed/slovenija_surs_census2002.parquet`): the four
  regional tables for NUTS0/NUTS3 and the three municipal tables for LAU. A 2002 region is used for religion, mother tongue and language of conversation when its
  2002 population equals the 2002 population of the current NUTS3 territory (0558601S summed by NUTS 2024 via
  the official LAU 2024 -> NUTS 2024 table; Mirna and Ankaran, created after 2007, were split from Trebnje and
  Koper in the same NUTS3, checked with 05C4004S). 8 of 12 regions qualify (all except Savinjska, Zasavska,
  Posavska, Osrednjeslovenska). Ethnicity uses all 12 regions, labelled "2002 statistical regions".
  Confidential cells ('z') are never filled: the published items are kept and the explicit residual
  "Not published (confidential)" = published regional total - sum of the published items is added
  (QUESTIONS.md Q16 = B); '-' = 0.
  **Municipalities (LAU 2024, QUESTIONS.md Q119.4 / Q12 = C)**: `05W1002S` (ethnicity: declared Slovenes /
  declared others / undeclared / did not want to reply / unknown, as published), `05W1006S` (religion, 9 main
  groups) and `05W1007S` (mother tongue, same 13 categories as the regions); no municipal table exists for the
  language of conversation in the family. The 192 municipalities of 2002 are matched to LAU 2024 by name
  (diacritics-safe; Šentjur pri Celju = Šentjur, Sveti Jurij = Sveti Jurij ob Ščavnici). A 2002 municipality
  is shown only if its territory is unchanged: its 2002 population equals the census 2002 population
  recalculated by SURS to the municipalities of 1 January 2007 (`0558601S`) and no municipality was split from
  it after 2007 (Ankaran from Koper, Mirna from Trebnje). 168 municipalities qualify; the 24 others (2006
  boundary changes, Koper, Trebnje), the municipalities created in 2006 and later, and every other LAU 2024
  region get 'no data'. Municipal labels equal to a regional label up to letter case and with the same
  Slovenia figure use the regional spelling; the others are kept as published (e.g. `druge veroizpovedi` at
  municipal level is broader than `Druge veroizpovedi` at regional level).
- **Files**: `<table>.json` (JSON-stat2 data), `<table>.meta.json` (PxWeb metadata, English labels) and
  `<table>.meta.sl.json` (same metadata with the original Slovenian labels). Reproduce:
  `pipeline/download_surs.py`.
