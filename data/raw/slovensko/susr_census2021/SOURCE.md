# ŠÚ SR — Population and Housing Census 2021 (SODB 2021): ethnicity, second ethnicity, mother tongue, religious belief (Statistical Office of the Slovak Republic)

- **Page**: https://www.scitanie.sk/en/population/basic-results/structure-of-population-by-ethnicity/SR/SK0/SR ("Population - Basic results"; the tables of www.scitanie.sk are rendered from the static JSON
  files below, the ones its XLSX/CSV export buttons use; files for the country, "All regions in the SR" and
  "All municipalities in the SR").
- **URLs**:
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_11_SR_SK0_SR.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_11_SR_SK0_KR.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_11_SR_SK0_OB.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_12_SR_SK0_SR.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_12_SR_SK0_KR.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_12_SR_SK0_OB.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_14_SR_SK0_SR.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_14_SR_SK0_KR.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_14_SR_SK0_OB.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_15_SR_SK0_SR.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_15_SR_SK0_KR.json?v=10
  - https://www.scitanie.sk/themes/web-sodb/assets/public/disem/data/Z01_15_SR_SK0_OB.json?v=10
- **Download date**: 2026-11-19, 2026-11-21 (per file below)
- **Licence**: https://slovak.statistics.sk/wps/portal/ext/Databases/Open_data/ (Statistical Office of the Slovak Republic open data: "All information is subject to the license terms of the Creative Commons Attribution License (cc-by) 4.0"). www.scitanie.sk itself shows no separate licence notice. Source to cite: Statistical
  Office of the Slovak Republic, Population and Housing Census 2021. Raw files **not versioned** because of their
  size (~600 MB); regenerate with the script.
- **Reference year**: 2021 (census reference moment 1 January 2021; population with permanent residence).
- **Layout**: `table.names` = categories with Slovak (`name`) and English (`name_en`) labels as published,
  `table.data` = {territory code: {name, types: {category code: {value, portion}}}}; `total` = all persons.
  Territory codes: SK0 (country), NUTS3 codes for kraje (SK010 ... SK042), municipality codes SK0<NUTS3 digits><okres
  digit><6-digit municipality code> (the last 6 digits = GISCO LAU `SK_<code>`).
  - Indicator 11 `Z01_11_*`: ethnicity (first stated ethnicity; one answer per person) incl. "iná" (other) and
    "nezistená" (not ascertained).
  - Indicator 12 `Z01_12_*`: "Number of population by another ethnicity" (second stated ethnicity, an optional
    question); `total` = persons with a second ethnicity recorded (incl. "nezistená"), not the whole population.
  - Indicator 14 `Z01_14_*`: mother tongue. Indicator 15 `Z01_15_*`: religious belief.
- **Files** (not versioned):
  - `Z01_11_SR_SK0_SR.json` (132880 bytes, SHA-256 ae79bb26e3b303e2deb623599a0e210b3329041b4a7ac0a68f17ed266acb81b1, downloaded 2026-11-19)
  - `Z01_11_SR_SK0_KR.json` (734766 bytes, SHA-256 51514c105f9e726306999d2c41cd20c2ef8ffa234f7ccbb8215fd9928115365a, downloaded 2026-11-19)
  - `Z01_11_SR_SK0_OB.json` (204263438 bytes, SHA-256 f337d11de9201aacea880a71f77bbaa62d17411314339a73680d0caf2dc86631, downloaded 2026-11-19)
  - `Z01_12_SR_SK0_SR.json` (132880 bytes, SHA-256 dd6e34ba2d49300a87bba738707d854cb72d3fe7be2c54d5b29338e9091b7f6d, downloaded 2026-11-21)
  - `Z01_12_SR_SK0_KR.json` (734766 bytes, SHA-256 cff69aa290b8d1e8d4c33274d15f555dfa82262ad1faaf9dd5d16282f724df0c, downloaded 2026-11-21)
  - `Z01_12_SR_SK0_OB.json` (195419972 bytes, SHA-256 24545a4b88f117390136226b2e19e8da2554d382674b6d6c32af7c34180b71e7, downloaded 2026-11-21)
  - `Z01_14_SR_SK0_SR.json` (123820 bytes, SHA-256 8e80bfaee46641d61e845ac47718e4eaebc6e192da09fb11d8da7c28c1a6b917, downloaded 2026-11-19)
  - `Z01_14_SR_SK0_KR.json` (700338 bytes, SHA-256 7fab75602cf0b13f0aa5e03a94383e6813897204d834919e4c328564ff14a6d8, downloaded 2026-11-19)
  - `Z01_14_SR_SK0_OB.json` (193650554 bytes, SHA-256 22f55bb2da974b4cb876535dc4248e78d157e51ab544555ff28b52480de1cb74, downloaded 2026-11-19)
  - `Z01_15_SR_SK0_SR.json` (120800 bytes, SHA-256 ea3a161eb093d4e2befc51f024ce8862fe44e4f6ae77c9613ac3f21b15c40232, downloaded 2026-11-19)
  - `Z01_15_SR_SK0_KR.json` (688862 bytes, SHA-256 20f5c89c75aeedf9ca61f35a703ce3d7b57fdbeb63b83a7764dac5c2d049e665, downloaded 2026-11-19)
  - `Z01_15_SR_SK0_OB.json` (190112926 bytes, SHA-256 2e202c5d9faaa45aaff2d2e504f642bf20be00ce007ccdb1752313d61250abd6, downloaded 2026-11-19)
- Transform: `pipeline/transform_susr_slovakia.py`.
