# SORS — 2002 Census of Population, Households and Dwellings: ethnicity, religion and mother tongue by district (timeline)

- **Publisher**: Statistical Office of the Republic of Serbia (SORS / RZS; in 2002 Републички завод за статистику
  Србије), census books "Попис становништва, домаћинстава и станова у 2002.", publications site
  https://publikacije.stat.gov.rs/ .
- **Files** (as downloaded, unchanged):
  - `G20024001.pdf` — https://publikacije.stat.gov.rs/G2002/Pdf/G20024001.pdf (book 1, ethnicity by settlement, municipality and district; 3558201 bytes, SHA-256 967311780d4d02282ea06a953104122616243b68f83336d38494a1393924ca65)
  - `G20024003.pdf` — https://publikacije.stat.gov.rs/G2002/Pdf/G20024003.pdf (book 3, religion and mother tongue (tables 1 and 2) by municipality and district; 3248725 bytes, SHA-256 8c5d35db4957987d40d38d0d221e617a29f985313d403e1fad7f64bb0986a842)
  - `nstj_territories_2011.json` — territory tree of https://data.stat.gov.rs/Home/Result/3102010403?languageCode=sr-Cyrl (14148 bytes, SHA-256 6e3316d255f1b440962ec2ef73fac741066bfa83938a16e9df1b81f48e33dd47)
- **Download date**: 2026-12-02
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): data "may be downloaded, reproduced,
  distributed, shared, and used for commercial and non-commercial purposes (unless otherwise indicated), provided
  that any changes to the data are clearly indicated" and SORS is cited. Changes made by this project: reshaping to
  the common long format, regions (NUTS 2) summed from their areas, and computing shares (value / published total).
- **Reference date**: 31 March 2002, 24:00 (census moment; permanent population). Territorial status of
  1 January 2002. The census was not conducted in AP Kosovo and Metohija (SORS note in the books).
- **Content**: book 1 lists ethnic groups with more than 2,000 members (the rest in "Остали", other); book 3 table 1
  = religion, table 2 = mother tongue (main languages, the rest in "Остали језици"); "–" = no occurrence. The NSTJ
  tree is the territory list (code, parent, name) embedded in the page of the 2011 census table 3102010403.
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_rzs_serbia_census2002_timeline.py` (text extracted with `pdftotext -table -enc UTF-8`,
  Xpdf 4).
