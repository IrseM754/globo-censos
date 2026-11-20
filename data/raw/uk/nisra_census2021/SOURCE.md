# NISRA — Census 2021 (Northern Ireland) main statistics: ethnic group, religion, main language, country of birth, passports held

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), Census 2021 main statistics
  (https://www.nisra.gov.uk/statistics/2021-census/results/main-statistics).
- **Tables** (publication page -> file):
  - MS-B01 Ethnic group: https://www.nisra.gov.uk/publications/census-2021-main-statistics-ethnicity-tables -> https://www.nisra.gov.uk/system/files/statistics/census-2021-ms-b01.xlsx
  - MS-B19 Religion: https://www.nisra.gov.uk/publications/census-2021-main-statistics-religion-tables -> https://www.nisra.gov.uk/system/files/statistics/census-2021-ms-b19.xlsx
  - MS-B12 Main language: https://www.nisra.gov.uk/publications/census-2021-main-statistics-language-tables -> https://www.nisra.gov.uk/system/files/statistics/census-2021-ms-b12.xlsx
  - MS-A16 Country of birth - basic detail: https://www.nisra.gov.uk/publications/census-2021-main-statistics-demography-tables-country-birth -> https://www.nisra.gov.uk/system/files/statistics/census-2021-ms-a16.xlsx
  - MS-A20 Passports held (person based) - basic detail (classification 1): https://www.nisra.gov.uk/publications/census-2021-main-statistics-demography-tables-passports-held -> https://www.nisra.gov.uk/system/files/statistics/census-2021-ms-a20.xlsx
- **Download date**: 2026-11-20
- **Licence**: Open Government Licence v3.0 (https://www.nisra.gov.uk/crown-copyright,
  https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Attribution: "Source: NISRA, Census 2021".
- **Reference year**: 2021 (census day 21 March 2021; usual residents; main language: usual residents aged 3+).
- **Layout**: each workbook has sheets Cover_sheet, Settlement, Ward, LGD, NI, Notes; table "a" (counts) starts at
  the row whose first cell is "Geography" (columns Geography, Geography code, total, categories), followed by
  table "b" (percentages, not used). LGD = the 11 Local Government Districts 2014 (N09 codes), NI = N92000002.
  Column labels carry "[note n]" markers and line breaks (removed by the transform). NISRA applies statistical
  disclosure control, so the Northern Ireland total differs by a few persons between tables.
- **Files** (versioned, ~1.7 MB):
  - `census-2021-ms-b01.xlsx` (347432 bytes, SHA-256 db6d0b27f5112d9ff891caa0aadbcc3fa333b738812f44db720283541cbe5bfb)
  - `census-2021-ms-b19.xlsx` (321101 bytes, SHA-256 bb043ddeff66f4e96fbb5603bdf2571445ad9d2c9c362ec7b8dd1cea98a8241d)
  - `census-2021-ms-b12.xlsx` (388783 bytes, SHA-256 f60287a5f713706555b3063046fe24f91bc34a654e688f77a66e6e3669059945)
  - `census-2021-ms-a16.xlsx` (360906 bytes, SHA-256 5da7d30e1f8ca8c3580e49fb285ee28b6531bf4515701541b06d2098d4d30945)
  - `census-2021-ms-a20.xlsx` (316886 bytes, SHA-256 5029c0ee28642322205c6ff972638954abfda610194b2e80e113b9339d5ff1e7)
- **Transform**: `pipeline/transform_nisra_ni.py` -> `data/processed/uk_nisra_census2021.parquet`.
