# SURS — foreigners by groups of citizenship, statistical and cohesion regions, 1 January 2026

- **Tables**: 05E1018S "Foreigners by groups of citizenship, statistical regions, Slovenia, annually"
  (Slovenian: "Tujci po skupinah državljanstev, statistične regije, Slovenija, letno") and 05E1014S "Foreigners by
  groups of citizenship, cohesion regions, Slovenia, annually" ("Tujci po skupinah državljanstev, kohezijske
  regije, Slovenija, letno").
- **API**: SURS SiStat PxWeb v1, https://pxweb.stat.si/SiStatData/api/v1/{en|sl}/Data/{05E1018S|05E1014S}.px; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2).
- **Download date**: 2026-11-26
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference date**: 1 January 2026 (annual population statistics of SURS, based on the Central Population
  Register). Shown as "population register, 1 Jan 2026, foreign residents only" (QUESTIONS.md Q11, Q58), never as
  a census.
- **Coverage**: FOREIGN RESIDENTS ONLY (persons without Slovenian citizenship); Slovenian citizens are not in these
  tables and are never derived from another source (Q58.3).
- **Extract**: latest year only, measure = "Number", sex = "Sex - TOTAL", every region (Slovenia, the 12 statistical
  regions = NUTS 3, the 2 cohesion regions = NUTS 2) and every group of citizenship as published (Former Yugoslavia,
  European Union, Other countries) with the total "Foreigners - TOTAL".
- **Files** (versioned; regenerate with `pipeline/download_surs_foreigners.py`):
  - `05E1018S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (1100 bytes, SHA-256 beb2f9b53852bc1ec24f0fd111003acf34c0cc9b54e1f703f3b2ab83a29d79c4)
  - `05E1018S.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2) (1691 bytes, SHA-256 e79d108746ef6461d642a71210a232b7302e87bfb487f67dd399fe73066205c3)
  - `05E1018S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (1106 bytes, SHA-256 d2dd2831f1a56f408a428059bef0b1077556300d9451b886079efa9b60400a63)
  - `05E1018S.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2) (1684 bytes, SHA-256 af7e1a8b245e80a0e7131b9bf58a9f1c42f1271cb2a1014ee8ffe76d8f6c6af4)
  - `05E1014S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (905 bytes, SHA-256 0f9c9c0a02edc45edfd86452d586cbd778c5402d5d1f2b0329177f839a56a25f)
  - `05E1014S.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2) (1222 bytes, SHA-256 6a8ed5328f867e872a0743a5716d73d8d57927dc31d00b32706954fef35aa740)
  - `05E1014S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (914 bytes, SHA-256 b6be7ecdb48492bdd70f0ce811ce99e615435c0192e3506fa5ffa0cbd328f2c8)
  - `05E1014S.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2) (1218 bytes, SHA-256 99cf4ddddce338835be0d33f2bf12691d1bcc54197fc8117c3f8c8d2c00a3c17)
- **Variable used** (transform: `pipeline/transform_surs_slovenia_foreigners.py`): group of citizenship ->
  `foreign_citizenship_country` (foreign residents only), Slovenia (NUTS 0), cohesion regions (NUTS 2), statistical
  regions (NUTS 3). The groups add up exactly to the published total (checked).
