# NISRA — Census 2001 (Northern Ireland) key statistics: country of birth, ethnic group, religion

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), 2001 Census key statistics (first published
  19 December 2002; republished on the NISRA website 31 March 2023, "Relocation of 2001 Census results to the NISRA
  website").
- **Page**: https://www.nisra.gov.uk/publications/2001-census-key-statistics-tables-ethnicity-identity-language-and-religion
- **Tables** (file URL):
  - KS05 Country of Birth: https://www.nisra.gov.uk/system/files/statistics/census-2001-ks05.xlsx
  - KS06 Ethnic Group: https://www.nisra.gov.uk/system/files/statistics/census-2001-ks06.xlsx
  - KS07A Religion: https://www.nisra.gov.uk/system/files/statistics/census-2001-ks07a.xlsx
- **Download date**: 2026-12-03
- **Licence**: Open Government Licence v3.0 (https://www.nisra.gov.uk/crown-copyright,
  https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Attribution: "Source: NISRA, Census 2001".
  Raw files versioned.
- **Reference date**: census day, 29 April 2001 (all persons = usually resident population).
- **Disclosure control** (Cover_sheet): "small counts in all tables issued for Northern Ireland are adjusted" and
  records were swapped; the cells of a row add up to its total, but districts need not add up exactly to Northern
  Ireland and the same area's total can differ by a few persons between tables.
- **Use**: older figures for the timeline (QUESTIONS.md Q84), counterpart of `uk/nisra_census2011_timeline`.
- **Layout**: sheets Cover_sheet, (NRA, DO,) Settlement, OA, SOA, Ward, DEA2014, LGD2014, LGD, AA1998, AA, NUTS3, ELB,
  HSSB, NI. Each data sheet: title rows, then a header row (geography name, code, "All persons", the counts
  "<variable>: <category>" and the same categories as percentages "... (%)", not used); sheet NI has no code column.
  Notes on the Cover_sheet: KS05 "European Union as defined on Census day (29 April 2001). 'Other EU countries'
  includes United Kingdom; part not specified and Ireland; part not specified"; KS07A "The term Catholic includes
  those respondents who gave their religion as Catholic or Roman Catholic".
- **LGD2014** (https://www.nisra.gov.uk/publications/2001-census-key-statistics-local-government-district-2014-and-district-electoral-area, published 27 September 2017): the 2001 key statistics for the 11 Local Government
  Districts that replaced the 26 districts in 2015 (N09000001-N09000011); "Census data are aggregated within
  different boundaries essentially by assembling small geographical building bricks" (Cover_sheet, lineage). They are
  NISRA's official figures for the new districts; nothing is re-estimated here.
- **Files**:
  - `census-2001-ks05.xlsx` (891676 bytes, SHA-256 9283df906ae9c68aea3d4a2bc982b63f3b40df2d272a922603e15ba2446f1cb2)
  - `census-2001-ks06.xlsx` (982390 bytes, SHA-256 8836d9ebccfef717b446604724b90df63ac75ed438d7975ab2f9e82057e78c22)
  - `census-2001-ks07a.xlsx` (949010 bytes, SHA-256 4072f51ef9063c102c9f2fa6ecd889642085c3cbc02a250f95abe8f8560d345d)
- **Transform**: `pipeline/transform_nisra_ni_census2001_timeline.py` ->
  `data/processed/uk_nisra_census2001_timeline.csv`.
