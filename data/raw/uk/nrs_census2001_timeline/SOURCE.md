# National Records of Scotland — Scotland's Census 2001, council areas: ethnic group, current religion, country of birth

- **Publisher**: General Register Office for Scotland (now National Records of Scotland, NRS), Scotland's Census 2001,
  census table data published on Scotland's Census.
- **Page**: https://www.scotlandscensus.gov.uk/documents/2001-census-table-data-council-area ("2001 census table data: council area", CSV files replicating the census tables).
- **URL**: https://www.scotlandscensus.gov.uk/media/evyneqox/council-area.zip (ZIP, 6184206 bytes, SHA-256 d8ff53c8ca10acc2e079558b3dbec7a8e0c604ad7a0099e544b033c5f442d4cb); the members below are extracted byte for byte.
- **Download date**: 2026-12-03
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/),
  as stated on the page ("All content is available under the Open Government Licence v3.0"). Crown copyright.
  Attribution: "Source: National Records of Scotland, Scotland's Census 2001". Raw files versioned.
- **Reference date**: census day, 29 April 2001 (all people = usually resident population).
- **Use**: older figures for the timeline (QUESTIONS.md Q84), counterpart of `uk/nrs_census2011_timeline`.
- **Layout**: title lines, then a header row of category labels as published (first cell empty, first label
  "ALL PEOPLE"), then one row for "SCOTLAND" and one per 2001 council area, identified by name only (e.g.
  "Argyll & Bute", "Edinburgh, City of", "Eilean Siar"). "-" = zero. Encoding: Latin-1.
- **Tables / files**:
  - `uv10.csv`: UV10 Ethnic group (Scotland) (2993 bytes, SHA-256 85b3889f64e5e50061dab96edcbd1ddcf25faec7751c9e2c07259bca33c33dfe)
  - `uv16.csv`: UV16 Current religion (Scotland) (2722 bytes, SHA-256 d25167bb0f87cf1b24f73d64d71cf1fba9fb66628fbb04b60b41e1a5eff42b11)
  - `uv08.csv`: UV08 Country of birth (11115 bytes, SHA-256 8b187c8a5b5d1d15c4827ae1fbcc2ab53c72b3fa2688a2b5ae3e054c03da2f67)
- **Not available in 2001**: language used at home or main language (only Gaelic ability was asked); passports.
- **Transform**: `pipeline/transform_nrs_scotland_census2001_timeline.py` ->
  `data/processed/uk_nrs_census2001_timeline.csv`.
