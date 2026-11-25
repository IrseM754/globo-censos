# Statistical Office of the Slovak Republic — population balance by citizenship and by country of birth, 31 December 2025

- **Cubes** (STATdata, section "Obyvateľstvo > Bilancie obyvateľstva"):
  - `om7003rr` "Bilancia podľa štátneho občianstva a pohlavia - SR-oblasť-kraj-okres, m-v"
    (English: "Dem. Balance by Citizenship,Sex - SR-Area-Reg-District,U-R").
  - `om7001rr` "Bilancia podľa krajiny narodenia a pohlavia - SR-oblasť-kraj-okres, m-v"
    (English: "Dem. Bal. by Coun. of Bir. and Sex-SR-Area-Reg-Dis,U-R").
  Indicator U_OM_0005 "Permanently living population on 31 December" (Slovak: "Trvalo bývajúce obyvateľstvo k 31.
  decembru"), sex = total, every country (citizenship / country of birth), year 2025.
- **API**: open-data API of STATdata, https://statdata.statistics.sk/public/api/dc (no key): `GET /public/<cube>/info` (metadata, saved as
  `<cube>.info.json`) and `GET /opendata/cube/dataset/<cube>/download?type=CSV&lang=EN|SK` (zip: data CSV,
  `structure.csv`, `codelists/`).
- **Download date**: 2026-11-25
- **Licence**: open data of the Statistical Office of the Slovak Republic, Creative Commons Attribution 4.0
  (CC BY 4.0) — https://slovak.statistics.sk/wps/portal/ext/Databases/Open_data/ ("All information is subject to the
  license terms of the Creative Commons Attribution License (cc-by) 4.0"). Source to cite: Statistical Office of the
  Slovak Republic, STATdata.
- **Reference date**: 31 December 2025 (annual population balance, from the register-based population statistics).
  Shown as "population register, 31 Dec 2025" (QUESTIONS.md Q11, Q48), never as a census.
- **Territories** (`e_nuts14_code`): SK0 (country), SK01-SK04 (NUTS 2), SK010-SK042 (kraje = NUTS 3), 79 okresy
  (SK0101-SK042B) and aggregates that are not partitions of the country at one level (`SK_CAP` Bratislava city,
  `SK0422_0425` Košice city, `URBN`/`RURN` urban/rural): the transform keeps only SK0, NUTS 2 and NUTS 3.
- **Files** (versioned; regenerate with `pipeline/download_susr_slovakia_register.py`):
  - `om7003rr.info.json` — https://statdata.statistics.sk/public/api/dc/public/om7003rr/info (1811 bytes, SHA-256 1bca6b67d9badfe98605335c2eabdb6b6639d72f706aff4d8bfeff05249179be)
  - `om7003rr_EN.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7003rr/download?type=CSV&lang=EN (197402 bytes, SHA-256 4cc34ead825a3ce35d6e011338d487d38e2e0c15907b38d4d2852e65f82d0d8f)
  - `om7003rr_SK.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7003rr/download?type=CSV&lang=SK (195489 bytes, SHA-256 56240f400b31e6225c6aaaa2592f09b689c57a867c3878c896979d2f26430d02)
  - `om7001rr.info.json` — https://statdata.statistics.sk/public/api/dc/public/om7001rr/info (1802 bytes, SHA-256 8f1ae462a80fb06fc981fe5bcf32ad518ee761c962838c129f1a36bb5959e967)
  - `om7001rr_EN.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7001rr/download?type=CSV&lang=EN (213040 bytes, SHA-256 6f34d099eb8f6ed404f5439b3c06e98269fb3c68f9be703a03d980c71ffe7fba)
  - `om7001rr_SK.zip` — https://statdata.statistics.sk/public/api/dc/opendata/cube/dataset/om7001rr/download?type=CSV&lang=SK (211405 bytes, SHA-256 f84486d9a9ab69b3b0b7d413c2cc3794885cfcdb6d407926162df7c3e282c840)
- **Variables used** (transform: `pipeline/transform_susr_slovakia_register.py`): citizenship -> `citizenship_country`,
  country of birth -> `country_of_birth`, for NUTS 0 SK, the NUTS 2 regions and the kraje (NUTS 3). The "Total"
  row is not a category; the countries add up exactly to it in every territory, and the kraje to the country (checked).
