# NISRA — Census 2011 (Northern Ireland) key statistics: ethnic group, country of birth, passports held, main language, religion

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), 2011 Census key statistics
  (first published 11 December 2012; republished on the NISRA website 1 August 2022).
- **Page**: https://www.nisra.gov.uk/publications/2011-census-key-statistics-tables-ethnicity-identity-language-and-religion
- **Tables** (file URL):
  - KS201NI Ethnic Group: https://www.nisra.gov.uk/system/files/statistics/census-2011-ks201ni.xlsx
  - KS204NI Country of Birth: https://www.nisra.gov.uk/system/files/statistics/census-2011-ks204ni.xlsx
  - KS206NI Passports Held (Classification 2): https://www.nisra.gov.uk/system/files/statistics/census-2011-ks206ni.xlsx
  - KS207NI Main Language: https://www.nisra.gov.uk/system/files/statistics/census-2011-ks207ni.xlsx
  - KS211NI Religion: https://www.nisra.gov.uk/system/files/statistics/census-2011-ks211ni.xlsx
- **Download date**: 2026-12-02
- **Licence**: Open Government Licence v3.0 (https://www.nisra.gov.uk/crown-copyright,
  https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Attribution: "Source: NISRA, Census 2011".
  Raw files versioned.
- **Reference date**: census day, 27 March 2011 (usual residents; main language: usual residents aged 3 and over).
- **Use**: older figures for the timeline (QUESTIONS.md Q84), counterpart of `uk/nisra_census2021`.
- **Layout**: sheets Cover_sheet, Settlement 2015, SA, SOA, Ward, LGD, DEA2014, LGD2014, AA, NUTS3, ELB, HSCT, NI.
  Each data sheet: title rows, then a header row whose first cell is the geography name ("LGD2014", "Geography"),
  with the code, the total ("All usual residents"...), the counts ("<variable>: <category>") and the same
  categories as percentages ("... (%)", not used). Notes are on the Cover_sheet (KS206NI: "Other" includes British
  Overseas Territories; KS204NI/KS206NI: EU and EEA as defined on census day).
- **LGD2014** (https://www.nisra.gov.uk/publications/2011-census-key-statistics-new-11-districts-northern-ireland): the 11 Local Government Districts that replaced the 26 districts in 2015 (codes
  N09000001-N09000011). NISRA's guidance note (https://www.nisra.gov.uk/files/nisra/publications/2011-census-results-new-11-districts-guidance-note.pdf) explains that these 2011 figures are not exact counts from
  the census database but were produced by aggregating the published Small Area statistics with a look-up that
  allocates each Small Area to one of the new districts (to avoid disclosure by differencing). They are NISRA's
  official figures for the new districts; nothing is re-estimated here.
- **Files**:
  - `census-2011-ks201ni.xlsx` (1049926 bytes, SHA-256 046b0ce31d6ed428083d9fa2395124de88d11e6377dccb91f557cca08da8566f)
  - `census-2011-ks204ni.xlsx` (955311 bytes, SHA-256 f195418110876a64d88ed0ec23201313d7e4f0f8b3e8a7beaf97acb0a8a6072c)
  - `census-2011-ks206ni.xlsx` (973392 bytes, SHA-256 3b1c638eaaef2964dc3d48eee0d716ae17374ac97fb11177c9d7e017714beb82)
  - `census-2011-ks207ni.xlsx` (1135105 bytes, SHA-256 375d9cbca2cdbd6358fc3d5ab6928fc3af4c9800ff89a5a7f0f277da5613a79c)
  - `census-2011-ks211ni.xlsx` (1011032 bytes, SHA-256 edd5eff88f6b213fc9665e0571a874d79eff07e073bc1f5234a92d7bcd135491)
- **Transform**: `pipeline/transform_nisra_ni_census2011_timeline.py` ->
  `data/processed/uk_nisra_census2011_timeline.csv`.
