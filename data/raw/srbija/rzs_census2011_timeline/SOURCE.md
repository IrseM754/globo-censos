# SORS — 2011 Census of Population, Households and Dwellings: ethnicity, mother tongue, religion, country of birth and citizenship by NSTJ territory (timeline)

- **Publisher**: Statistical Office of the Republic of Serbia (SORS / RZS), dissemination database
  https://data.stat.gov.rs/ , area "2011 Census" (Попис 2011).
- **Tables** (page; data requested with the page's own POST to `https://data.stat.gov.rs/Home/DisplayResult`, in Serbian Cyrillic):
  - 3102010403: https://data.stat.gov.rs/Home/Result/3102010403?languageCode=sr-Cyrl -> `ethnicity.json` (832 records, 349095 bytes, SHA-256 a94c0fa77e9faff653fe0999f57ed5e8e7f5d9326637d6e829b1f0e3b059e447)
  - 3102010401: https://data.stat.gov.rs/Home/Result/3102010401?languageCode=sr-Cyrl -> `mother_tongue.json` (672 records, 219945 bytes, SHA-256 cb6e8e399189e64c937b71f7266393d065b6aa47b603a79efe92d859001074d1)
  - 3102010402: https://data.stat.gov.rs/Home/Result/3102010402?languageCode=sr-Cyrl -> `religion.json` (448 records, 150363 bytes, SHA-256 00209ddf1413e65ac7acd26eafb1d459298a49c110f0a74666fd9ad625ff2286)
  - 3102010903: https://data.stat.gov.rs/Home/Result/3102010903?languageCode=sr-Cyrl -> `country_of_birth_citizenship.json` (960 records, 357888 bytes, SHA-256 d04de60128ad8accab225591c351c1f05f8cb813194e2351264a11bbb3ee7ded)
- **Download date**: 2026-12-02
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): data "may be downloaded, reproduced,
  distributed, shared, and used for commercial and non-commercial purposes (unless otherwise indicated), provided
  that any changes to the data are clearly indicated" and SORS is cited. Changes made by this project: reshaping to
  the common long format and computing shares (value / published Total).
- **Reference date**: 30 September 2011, 24:00 (census moment). The census was not conducted in AP Kosovo and
  Metohija; in Preševo and Bujanovac coverage was reduced by the boycott of most of the Albanian community (SORS
  note in the census publications).
- **Content**: one JSON record per combination (territory = NSTJ code; `Vrednost` = value; status flags kept;
  "…" = not available), plus the code lists of the page (`labels`: some records carry only the code).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_rzs_serbia_census2011_timeline.py`.
