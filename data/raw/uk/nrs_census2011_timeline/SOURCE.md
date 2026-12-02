# National Records of Scotland — Scotland's Census 2011, council areas: ethnic group, country of birth, religion, language used at home

- **Publisher**: National Records of Scotland (NRS), Scotland's Census 2011, census table data.
- **Page**: https://www.scotlandscensus.gov.uk/documents/2011-census-table-data-council-area-2011 ("Council Area 2011: Bulk data files").
- **URL**: https://www.scotlandscensus.gov.uk/media/hjmd0oqr/council-area-blk.zip (ZIP, 8309809 bytes, SHA-256 e3b7b4c406e05ecb34054907dbaa1553a9ff79ca06a93c30fb780bbf7117816e); the members below are extracted byte for byte.
- **Download date**: 2026-12-02
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/),
  as stated on the NRS page ("All content is available under the Open Government Licence v3.0"). Crown copyright.
  Attribution: "Source: National Records of Scotland, Scotland's Census 2011". Raw files versioned.
- **Reference date**: census day, 27 March 2011 (usual residents; language: usual residents aged 3 and over).
- **Use**: older figures for the timeline (QUESTIONS.md Q84), counterpart of `uk/nrs_census2022`.
- **Layout** (bulk files): a header row of category labels as published (first cell empty), then one row per area:
  `S92000003` (Scotland) and the 32 council areas of 2011 by their 2011 GSS code (`S12...`). Counts use thousands
  separators inside quotes ("5,295,403"); "-" = zero. Category labels are the same as in the standard files of the
  same page (which carry the titles and the footer "In order to protect against disclosure of personal information,
  some records have been swapped between different geographic areas"). 2011 cells are not perturbed: the
  categories of every row add up exactly to the row total.
- **Tables / files**:
  - `KS201SC.csv`: KS201SC Ethnic group (5658 bytes, SHA-256 20916ec75f0f462a072c66786c6979872ca47b4c389a7d4c89f186fb945dc1c1)
  - `QS203SC.csv`: QS203SC Country of birth (detailed) (13490 bytes, SHA-256 1f41207668a3ad81aa80319c16b8b80abb51f01c580c15b3ede8e29b582145b5)
  - `KS209SCb.csv`: KS209SCb Religion (Church of Scotland, Roman Catholic, Other Christian separately) (3112 bytes, SHA-256 a6854e8839cd6eaba49f0a80ad173d7b5de32cfac1a616be3d19617d4320e40d)
  - `KS206SC.csv`: KS206SC Language (proficiency in English, Gaelic, Scots, language other than English used at home) (3643 bytes, SHA-256 58b9ad631b1355b50051a2a999feacf73a709276ea2f73ae5caf1ad275b4584e)
- **Not available in 2011**: passports held (asked only from 2022 in Scotland); main language (the 2011 question
  was "Do you use a language other than English at home?").
- **Transform**: `pipeline/transform_nrs_scotland_census2011_timeline.py` ->
  `data/processed/uk_nrs_census2011_timeline.csv`.
