# Statistics Estonia — population register statistics, 1 January 2026 (RV0222U, RV066, RV068, RV069U)

- **Tables**:
  - RV0222U "Population by sex, ethnic nationality and county, 1 January" (Estonian: "Rahvastik soo, rahvuse ja
    maakonna järgi, 1. jaanuar").
  - RV066 "Population by citizenship and sex, 1 January" (whole country; 181 items: citizenship total, Estonian,
    foreign, groups by continent with their countries, undetermined, unknown).
  - RV068 "Population by citizenship and place of residence, 1 January" (9 items: Total, Estonia, EU country
    (excl. Estonia), Non-EU country with ..Russia, ..Ukraine, ..Belarus, Not specified, Country unknown; whole
    country, settlement regions, the 5 regions = NUTS 3, the 15 counties, the 79 municipalities and their parts).
  - RV069U "Population by country of birth/citizenship, county, sex and age group, 1 January" (16 items: Total,
    Estonia, EU country (excl. Estonia) with 4 countries, Non-EU country with 6 countries, Not specified, Country
    unknown; whole country, the 15 counties and "County unknown").
- **API**: Statistics Estonia PxWeb, https://andmed.stat.ee/api/v1/{en|et}/stat/<table>; English (`en`) and Estonian (`et`).
- **Download date**: 2026-11-26
- **Licence**: Creative Commons BY-SA 4.0 — "Statistics Estonia's open data can be shared under Creative Commons (CC)
  licence BY-SA 4.0" (statement on https://andmed.stat.ee/en/stat). Source cited as: Statistics Estonia, population
  statistics. Derived data from this source are shared under the same licence.
- **Reference date**: 1 January 2026 (annual population figures of Statistics Estonia, compiled from the
  population register). Shown as "population register, 1 Jan 2026" (QUESTIONS.md Q11, Q48), never as a census.
- **Extract**: latest year of each table only, sex = "Males and females", age group = "Age groups total", every
  other dimension in full (all places of residence, counties, citizenships, countries).
- **Files** (versioned; regenerate with `pipeline/download_stat_estonia_register.py`):
  - `RV0222U.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV0222U (1307 bytes, SHA-256 99ea17caee13237d471def41c7e5fb2b6269b8a79fb92416ef1109e467a084ed)
  - `RV0222U.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV0222U (POST, json-stat2) (2925 bytes, SHA-256 11e11d9008058cbb37ad1649fa4233bcda09e3c5aa729d1629d7e432afe9c760)
  - `RV0222U.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV0222U (1312 bytes, SHA-256 0ea4e0bc4f302b55a08d897467e1be3903222662cda4043345b18e4ba6118370)
  - `RV0222U.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV0222U (POST, json-stat2) (2924 bytes, SHA-256 0fddeee784bf4bd1a4d8b57015e703f8d67f5b93e2da3d2f9524f31318576a55)
  - `RV066.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV066 (4280 bytes, SHA-256 ce07a268f17854dc7dae513bf0ee4dcdc95fe6d830174f2ef77c8c62011808f5)
  - `RV066.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV066 (POST, json-stat2) (6726 bytes, SHA-256 420ba406b411806ca413d2c0150e1d4f7098aafcb7330bc663500981b6d55827)
  - `RV066.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV066 (4155 bytes, SHA-256 daaa9d2f7d5c82f1a805f090bb81eddedec4fe954691c0f77a7b56c85e741da2)
  - `RV066.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV066 (POST, json-stat2) (6600 bytes, SHA-256 00e283767d79ca7ba66d96f0b45dce1e370e4745feea97c6373f5328fb6cc9a4)
  - `RV068.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV068 (11527 bytes, SHA-256 ad5f95246d9597ebef78e5c9271cf515a896c9f5175a085c53db6d0df7468a22)
  - `RV068.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV068 (POST, json-stat2) (22454 bytes, SHA-256 ab6dfd4d31a47c5093531b997d793f807beb534aea3abc8952a296ce90939fe8)
  - `RV068.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV068 (10036 bytes, SHA-256 f02bc653dbceaf2c8c8df66edcd8c213b503dbfc8849dcbb83cfbab8284661ac)
  - `RV068.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV068 (POST, json-stat2) (20956 bytes, SHA-256 69ae217ca294f98e6514ff2d9552d239a9561bf6c4f0fd129879be2f8ddb10f3)
  - `RV069U.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV069U (1759 bytes, SHA-256 1f397c638e3f2665997cbc831a15e043586c41ee9457d085e9915f5a72bf6e37)
  - `RV069U.en.json` — https://andmed.stat.ee/api/v1/en/stat/RV069U (POST, json-stat2) (5021 bytes, SHA-256 813a6169e7cecacd36a90ee1dcd27b34e4253c9d20f9b53703e61e486951c14a)
  - `RV069U.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV069U (1757 bytes, SHA-256 e1769eee77b1bd2e06f0fc089971e11f5671f0c1d53fd8b81736a654b882a49a)
  - `RV069U.et.json` — https://andmed.stat.ee/api/v1/et/stat/RV069U (POST, json-stat2) (5007 bytes, SHA-256 0c743217daed8f3d9bb625b8be8623752e1086d6c903c1633e6d16247e7665f6)
- **Variables used** (transform: `pipeline/transform_stat_estonia_register.py`):
  - RV0222U ethnic nationality -> `ethnicity`, whole country (NUTS 0 EE and NUTS 2 EE00) and the 15 counties
    (`EE_<EHAK county code>`, `data/boundaries/EHAK2017.*`). The item "Other ethnic nationalities" is the sum of the
    eleven nationalities listed under it plus the ones not listed: the listed ones are used and the rest is the
    explicit residual "Other ethnic nationalities (not listed separately)" = "Other ethnic nationalities" - sum of
    the listed ones (difference of published figures). The municipalities and the NUTS 3 regions keep the 2021
    census (the table is published by county only).
  - RV066 citizenship by country -> `citizenship_country`, whole country only (NUTS 0 EE, NUTS 2 EE00). The
    continent groups are not categories: their countries are, plus, where the countries listed under a group do
    not add up to it, the residual "<group> (not listed separately)" (difference of published figures).
  - RV068 citizenship -> `citizenship`, whole country, NUTS 3, counties and municipalities (LAU 2024): Estonia,
    EU country, Russia, Ukraine, Belarus, the residual "Other non-EU country (not listed separately)" = Non-EU
    country - Russia - Ukraine - Belarus, Not specified, Country unknown. Replaces the census citizenship status.
  - RV069U country of birth -> `country_of_birth`, whole country and the 15 counties, with the same residual rule
    inside "EU country (excl. Estonia)" and "Non-EU country". Replaces the census country of birth by county.
