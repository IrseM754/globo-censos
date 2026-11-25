# INSTAT — Population and Housing Census 2023, tables by prefecture (Institute of Statistics, Albania)

- **Database**: INSTAT PX-Web, Census 2023 → Census by prefecture (folder `Census_Qark`) and Census (folder `Cens`, Albania):
  https://databaza.instat.gov.al:8083/pxweb/en/DST/START__Census2023__<folder>/<table>/
  (the PX-Web JSON API is disabled; the tables are downloaded through the web form, all values selected,
  as JSON-stat: `pipeline/download_instat_albania.py`)
- **Download date**: 2026-11-25
- **Licence**: not clear. A 2026 INSTAT answer to a user request (https://www.instat.gov.al/media/iamnky2f/pergjigjet-prill-2026.docx; see also the dissemination
  policy guideline, https://www.instat.gov.al/media/nvfpwhqj/dissemination-policy-guideline.pdf) says its statistics may be used and shared free of charge with the source cited
  ("Source: INSTAT – Institute of Statistics, <title>, <year>"), but several INSTAT publications
  carry a notice requiring prior written permission for reproduction. Shown citing the source;
  **raw files not versioned** (CLAUDE.md; regenerate with `pipeline/download_instat_albania.py`);
  permission to be requested before launch (Phase 7). Source: INSTAT, Population and Housing Census 2023.
- **Reference year**: 2023 (census reference date 15 September 2023; results published 2024).
  Ethnicity, religion and language were voluntary questions; the published tables include the
  categories for no answer / not available. Country of birth and citizenship are published for a short
  list of countries plus "Other country" (and "Stateless" for citizenship).
- **Tables**:
  - `CENS_12.en.json`: 1.12 Resident population by ethnicity (ethnic and cultural affiliation) and sex, by prefecture (3802 bytes, SHA-256 ede0f0d9a6d28e07c641d9f683118344a27a8fd06f91f0980a2e850ed293d051)
  - `CENS_12.sq.json`: 1.12 Resident population by ethnicity (ethnic and cultural affiliation) and sex, by prefecture (3848 bytes, SHA-256 e8566ba66c5338e36e51f5418fce4748d9b17ec19ae48b604147de3db042f8c6)
  - `CENS_13.en.json`: 1.13 Resident population by religion and sex, by prefecture (3543 bytes, SHA-256 d640b58be99f815118e5d1f5a2b1dcb66e4f796ef08af7dec30c7e844e4f9242)
  - `CENS_13.sq.json`: 1.13 Resident population by religion and sex, by prefecture (3575 bytes, SHA-256 886af7fb92862e276cac0cbaa7ce86f09c31d5af39dace575a7d5c691a00de58)
  - `CENS_14.en.json`: 1.14 Resident population by language usually spoken at home and sex, by prefecture (2442 bytes, SHA-256 43360086a51b8509692399e765e64449406ab2479eeeea78c3491a8ed39555cd)
  - `CENS_14.sq.json`: 1.14 Resident population by language usually spoken at home and sex, by prefecture (2470 bytes, SHA-256 3153ad76297b7e0f75822d639993f4ce3abdab47f9ae9b779441490918352353)
  - `CENS_9.en.json`: 1.9 Resident population by country of birth and sex, by prefecture (2910 bytes, SHA-256 b90b12d28bc00804e902136938764990ac1c5e83fb42f26c89aec1918c3173a4)
  - `CENS_9.sq.json`: 1.9 Resident population by country of birth and sex, by prefecture (2940 bytes, SHA-256 b072083aa9044f34ece2e83919883009fcdf8f9fe7a9272e41934e3fb2c94fd4)
  - `CENS_5.en.json`: 1.5 Resident population by citizenship and sex, by prefecture (2931 bytes, SHA-256 e4926b9deeb5c7074e1135027f7f1c7f7e157ceb919e2e3c6edec3838cb09542)
  - `CENS_5.sq.json`: 1.5 Resident population by citizenship and sex, by prefecture (2986 bytes, SHA-256 41797e024652df8b2f44f75feb8216a403f627a3725c077e465cb58626ed4d2b)
  - `CE14.en.json`: Resident population by ethnicity and sex, Albania (1438 bytes, SHA-256 4fc026bc09b73e27bd7aedfe298a33867840b7f2dd0afa094fa82d2fb7e0619d)
  - `CE14.sq.json`: Resident population by ethnicity and sex, Albania (1517 bytes, SHA-256 48ce4bbe0a54df950c185c93984bc4ce06e4c98a73a14b1aacdb6d8157f6cd3c)
  - `CE15.en.json`: Resident population by religion and sex, Albania (1399 bytes, SHA-256 5b9ae65fd3df7b8410b47943155537be0095cce49a3835d2b243d47224eac55e)
  - `CE15.sq.json`: Resident population by religion and sex, Albania (1441 bytes, SHA-256 6cf8eface6019fdf324e549d1a55618c1a41c440b2a6e0d2cee9064673401af0)
  - `CE16.en.json`: Resident population by language usually spoken at home and sex, Albania (1073 bytes, SHA-256 cecbe64b5a05489abd41c17723a5516b3b97cad6face32718043eb6210c9f43e)
  - `CE16.sq.json`: Resident population by language usually spoken at home and sex, Albania (1111 bytes, SHA-256 6a66c18b3ef14f6c666fc291506e721fa4c017fdea96570524a43e53a6fa4a13)
  - `CE11.en.json`: Resident population by country of birth and sex, Albania (1215 bytes, SHA-256 3da7e044fb313afa6b3ade1986b1adb4c5b2ed6bc2366ed7a124f949dde8d997)
  - `CE11.sq.json`: Resident population by country of birth and sex, Albania (1258 bytes, SHA-256 f8c49be03ec84aaa4c2382f7427634ae99dc73a818b4efd3c68da6b78a864578)
  - `CE5.en.json`: Resident population by country of citizenship and sex, Albania (1268 bytes, SHA-256 655c4010adfbd06dbf20a83721008ed49bcf244352c9ac9821dec919f52ad9b7)
  - `CE5.sq.json`: Resident population by country of citizenship and sex, Albania (1313 bytes, SHA-256 1eaaebfffe5b6d466dca56a78c876f1455d8369ad8a506bd6ee36e520d2cb39d)
- **Geography**: Albania and its 12 prefectures (qarqe) = NUTS 3 (NUTS2024 AL011–AL035); country = NUTS 0 (AL).
- **Files**: `<table>.<lang>.json` (JSON-stat, `en` English labels, `sq` Albanian labels; same codes).
- **Use**: `pipeline/transform_instat_albania.py` -> `data/processed/shqiperia_instat_census2023.csv`
  (sex = Total; `category` = Albanian label, English label in the `.labels_en.json` sidecar).
