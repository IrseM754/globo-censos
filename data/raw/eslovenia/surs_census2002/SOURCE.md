# SURS — Census 2002 (Statistical Office of the Republic of Slovenia, SiStat)

- **API**: https://pxweb.stat.si/SiStatData/api/v1/en/Data/<table>.px (PxWeb v1; metadata via GET, data via POST with all values selected, format json-stat2)
- **Download date**: 2026-11-18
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
- **Geography**: statistical regions as of 2002 (12; names differ from today for Spodnjeposavska → Posavska and
  Notranjsko-kraška → Primorsko-notranjska, and some municipalities moved between regions in 2015, so 2002
  regions are not identical to NUTS2024 NUTS3); municipalities as of 2002 (193).
- **Files**: `<table>.json` (JSON-stat2 data) and `<table>.meta.json` (PxWeb metadata). Reproduce:
  `pipeline/download_surs.py`.
