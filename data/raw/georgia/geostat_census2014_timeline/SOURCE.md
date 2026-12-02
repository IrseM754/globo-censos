# Geostat — 2014 General Population Census of Georgia: ethnicity, native language and religion by region

- **Publisher**: National Statistics Office of Georgia (Geostat).
- **API**: Geostat PxWeb, https://pc-axis.geostat.ge/PXWeb/api/v1/{lang}/Database/Population Census 2014/ (database "Database", folder "Population Census 2014 / Demographic And Social Characteristics"); English (`en`)
  and Georgian (`ka`). Census page: https://www.geostat.ge/en/modules/categories/568/2014-general-population-census
- **Reference date**: 5 November 2014 (census day). Permanent population of the territory covered by the census:
  Abkhazia (Autonomous Republic of Abkhazia) and the Tskhinvali region (South Ossetia) were not enumerated.
- **Download date**: 2026-11-24
- **Licence**: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): Geostat allows downloading, using, adapting, modifying, creating
  derivative works of and sharing its statistical data for any purpose without prior permission; users should
  indicate Geostat as the source. Files versioned.
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat extract with every
  value of every dimension):
  - `17.meta.en.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/en/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/17_Total%20population%20by%20regions%20and%20ethnicity.px/ (853 bytes, SHA-256 a47ba3141fe787665b727146337dfd3487a221625ec597f990e6b78fe5fc9ca9)
  - `17.en.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/en/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/17_Total%20population%20by%20regions%20and%20ethnicity.px/ (5012 bytes, SHA-256 94810e26ed5740545f0d108eaf51af39ebfdd51b35c7854d2e8c132d44192db1)
  - `17.meta.ka.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/ka/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/17_Total%20population%20by%20regions%20and%20ethnicity.px/ (1804 bytes, SHA-256 f42f55a557b90a503c9b580a5f2fe2561ca7376ea9f71bcaaec887440c4b4999)
  - `17.ka.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/ka/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/17_Total%20population%20by%20regions%20and%20ethnicity.px/ (6209 bytes, SHA-256 6b800b09b1e229b27776917d45573ef926ffdc55eb8be50a4973fea1b895e8f0)
  - `20.meta.en.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/en/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/20_Population_by_region%2C_by_native_languages_and_fluently_speak_Georgian....px/ (973 bytes, SHA-256 0e96c98f5b569831f39f74c534350d1d8d4e4e9f8148ead03a8ff1940f3da521)
  - `20.en.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/en/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/20_Population_by_region%2C_by_native_languages_and_fluently_speak_Georgian....px/ (5100 bytes, SHA-256 02756529ddbda62e451be869898bdb387f0ff7b356fdad3c26fd2ae60529fe56)
  - `20.meta.ka.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/ka/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/20_Population_by_region%2C_by_native_languages_and_fluently_speak_Georgian....px/ (2050 bytes, SHA-256 f4e8c8521aa0e925624022e29083452fde2509dc79b77f30285ac089b143b4b9)
  - `20.ka.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/ka/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/20_Population_by_region%2C_by_native_languages_and_fluently_speak_Georgian....px/ (6262 bytes, SHA-256 9488cc74855c419d4b5f5698a78ac9c01d389fc7b23860bdc2a3bf227b2cd3df)
  - `22.meta.en.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/en/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/22_Population%20by%20regions%20and%20religion.px/ (839 bytes, SHA-256 b2d4dd2197519b32ec9ee39184a77feefe5656a5a1af8bb67669ef6eeeb0e978)
  - `22.en.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/en/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/22_Population%20by%20regions%20and%20religion.px/ (4408 bytes, SHA-256 e5967331afae921b2b6333ec8c1ef57c85b244277d068973205a63f5d7c126ba)
  - `22.meta.ka.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/ka/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/22_Population%20by%20regions%20and%20religion.px/ (1821 bytes, SHA-256 a75d058dfcfaefa5353eb77e3ecc532fffaee97a50a97c41d616aeea62e83ec9)
  - `22.ka.json` — https://pc-axis.geostat.ge/PXWeb/api/v1/ka/Database/Population%20Census%202014/Demographic%20And%20Social%20Characteristics/22_Population%20by%20regions%20and%20religion.px/ (5586 bytes, SHA-256 949882975f51ae66ae9f6c863fdc8502b1ac09737156a9a4fb065975d0b192ce)
- **Confidentiality**: cells of 10 or fewer persons are published as ".." or "..." (footnote value "… is less or
  equal to 10" of the Regions dimension; JSON-stat `status`). The transform shows the gap as an explicit residual
  "Not published (10 or fewer)" = published total − published categories (QUESTIONS.md Q16 = B).
- **Variables used** (transform: `pipeline/transform_geostat_georgia_census2014_timeline.py`, Urban/Rural = total and, in table 20,
  fluency in Georgian = total):
  - 17 ethnicity -> `ethnicity`
  - 20 native languages -> `mother_tongue`
  - 22 religion -> `religion`
- **Geography**: the 9 regions (mkhare), the city of Tbilisi and the Autonomous Republic of Adjara, drawn on the
  OCHA COD-AB geometry of Geostat's administrative units (`data/raw/georgia/ocha_cod_ab/`, boundary version
  GEADM2019).
