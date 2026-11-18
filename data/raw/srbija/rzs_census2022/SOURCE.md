# RZS — 2022 Census of Population, Households and Dwellings: Excel tables (Statistical Office of the Republic of Serbia)

- **Source page**: https://popis2022.stat.gov.rs/en-US/popisni-podaci-eksel-tabele/ (sections "Areas" and "Municipalities")
- **Download date**: 2026-11-18
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): files and statistical data
  "may be downloaded, reproduced, distributed, shared, and used for commercial and non-commercial purposes
  (unless otherwise indicated), provided that any changes to the data are clearly indicated" and SORS is cited.
  Source: Statistical Office of the Republic of Serbia (SORS/RZS), 2022 Census. Changes made by this project:
  only reshaping to the common long format and computing shares (value / published Total).
- **Reference year**: 2022 (census reference moment 30 September 2022, 24:00).
- **Coverage**: the census was not conducted in AP Kosovo and Metohija; its row in every table is `...`
  ("data not available"). Serbia's NUTS2024 regions do not include that territory.
- **Files** (saved as published; regenerate with `pipeline/download_rzs_serbia.py`):
  - `areas_1_ethnicity.xlsx` — Population by ethnicity (nacionalna pripadnost), by areas (section "Areas"); https://popis2022.stat.gov.rs/media/31376/1_stanovnistvo-prema-nacionalnoj-pripadnosti.xlsx (23507 bytes, SHA-256 62d3939d664b7c7da65aa3054bbabe99427420dc803d4831a9c267cf13047bc6)
  - `areas_8_place_of_birth_citizenship.xlsx` — Population by the place of birth and citizenship, by areas (section "Areas"); https://popis2022.stat.gov.rs/media/31383/8_stanovnistvo-prema-mestu-rodjenja-i-drzavljanstvu.xlsx (19924 bytes, SHA-256 012c8ea2cbea80dc79349d501bbb606462d01d021ed3fded212ca8dda4017551)
  - `municipalities_6_religion.xlsx` — Population by religion and sex, by municipalities and cities (area rows included) (section "Municipalities"); https://popis2022.stat.gov.rs/media/31365/6_stanovnistvo-prema-veroispovesti.xlsx (82764 bytes, SHA-256 51c8c9a5ba8da86c1f2ab599e59d1200e7bad1b61b236700c290441d390b13cb)
  - `municipalities_7_mother_tongue.xls` — Population by mother tongue and sex, by municipalities and cities (area rows included) (section "Municipalities"); https://popis2022.stat.gov.rs/media/31366/7_stanovnistvo-prema-maternjem-jeziku.xls (569856 bytes, SHA-256 e47bcd85f77a3fbca9df866cb7bd0ef14154464726af9b8330c977ca0339450a)
- **Variables used** (transform: `pipeline/transform_rzs_serbia.py`):
  - ethnicity (национална припадност) -> `ethnicity`
  - religion (вероисповест) -> `religion`
  - mother tongue (матерњи језик) -> `mother_tongue`
  - place of birth (Serbia / countries of the former SFRY before or after independence / other countries / unknown) -> `place_of_birth`
  - citizenship status (Serbian / Serbian and another / another country / stateless) -> `citizenship`
- **Labels**: bilingual as published (Serbian Cyrillic and English); `category` keeps the Cyrillic label and
  `config/categories.yaml` takes the English label published by RZS.
- **Geography**: areas (области, 24 + City of Belgrade) = NUTS 3 (NUTS2024 RS1xx/RS2xx); regions = NUTS 2;
  Republic = NUTS 0 (RS). Municipalities/cities (LAU) are in two of the files but not used yet (no LAU geometry).
