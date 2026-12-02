# SURS — foreigners by groups of citizenship, statistical and cohesion regions, older years

- **Tables**: 05E1018S "Foreigners by groups of citizenship, statistical regions, Slovenia, annually"
  (Slovenian: "Tujci po skupinah državljanstev, statistične regije, Slovenija, letno") and 05E1014S "Foreigners by
  groups of citizenship, cohesion regions, Slovenia, annually" ("Tujci po skupinah državljanstev, kohezijske
  regije, Slovenija, letno").
- **API**: SURS SiStat PxWeb v1, https://pxweb.stat.si/SiStatData/api/v1/{en|sl}/Data/{05E1018S|05E1014S}.px; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2; `<table>.notes.<lang>.px` = PC-Axis answer of the same selection for 2011, kept for the
  table notes).
- **Years**: 2011, 2016, 2021 (1 January; the tables start in 2011).
- **Download date**: 2026-12-02
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Coverage**: FOREIGN RESIDENTS ONLY (persons without Slovenian citizenship); Slovenian citizens are not in these
  tables and are never derived from another source (Q58.3).
- **Table notes** (in the .px files): citizens of Croatia are counted in "Former Yugoslavia" until 2013 and in
  "European Union" from 2014; citizens of the United Kingdom in "European Union" until 2020 and in "Other countries"
  from 2021. Statistical regions follow NUTS 3; "data on changes of individual statistical regions" are linked by
  SURS (https://www.stat.si/StatWeb/File/DocSysFile/9431/).
- **Region check tables** (same API, Slovenian `sl` edition, json-stat2, sex = total, age = total, every region):
  05C2002S "Population by sex and age, statistical regions, Slovenia, annually" (1 January of each year) and
  05C4004S "Population by large and 5-year age groups and sex, municipalities, Slovenia, half-yearly" (first
  half-year = 1 January): a statistical region of the year is today's region when its population equals the sum of
  the population of today's municipalities of that NUTS 3 unit (`<table>.<year>.sl.json`).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest year comes from `../surs_foreigners/`.
- **Files** (versioned; regenerate with `pipeline/download_surs_slovenia_timeline.py`):
  - `05E1018S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (1100 bytes, SHA-256 beb2f9b53852bc1ec24f0fd111003acf34c0cc9b54e1f703f3b2ab83a29d79c4)
  - `05E1018S.2011.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2011) (1656 bytes, SHA-256 03f7811e786217953b20e475233023704cf64e84159a8ec73aad1a8c58e91b81)
  - `05E1018S.2016.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2016) (1670 bytes, SHA-256 96dd774820489c8b8ac85d9a031fe6c14cbace0d9694c314c05f9292f9721f1d)
  - `05E1018S.2021.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, json-stat2, 2021) (1684 bytes, SHA-256 f61e22ac68f8e946676bcf2a230fbef29811f93525aa6616139ab484ab15eea3)
  - `05E1018S.notes.en.px` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1018S.px (POST, px, 2011) (6542 bytes, SHA-256 35677714fea45d77cc8545ed4faccbe5ce6d714dfa48a44834fd0184a94ea2c4)
  - `05E1018S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (1106 bytes, SHA-256 d2dd2831f1a56f408a428059bef0b1077556300d9451b886079efa9b60400a63)
  - `05E1018S.2011.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2011) (1649 bytes, SHA-256 0158906fe365322e1206112314bad01c7cfeb536d064cb8f1d98503fe78f8095)
  - `05E1018S.2016.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2016) (1663 bytes, SHA-256 28616b0ab4a1e537e52777cfb7f7fd438ad8bd6acdeab846d77bf5f4fd57f67d)
  - `05E1018S.2021.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, json-stat2, 2021) (1677 bytes, SHA-256 37e8dc1b314666bfe31f193d2a4ed7b3f6c29234c2e0fedc6524b283476d3d00)
  - `05E1018S.notes.sl.px` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1018S.px (POST, px, 2011) (6542 bytes, SHA-256 35677714fea45d77cc8545ed4faccbe5ce6d714dfa48a44834fd0184a94ea2c4)
  - `05E1014S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (905 bytes, SHA-256 0f9c9c0a02edc45edfd86452d586cbd778c5402d5d1f2b0329177f839a56a25f)
  - `05E1014S.2011.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2011) (1213 bytes, SHA-256 20450f9dc2596fcb6bfb9c1628213d66f2adb43d578be69c02a89921ad709f33)
  - `05E1014S.2016.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2016) (1215 bytes, SHA-256 b1ad30eb7db2dbf97188ff5091f4925d05e96d629c2bac19c81ebdc5b63f4582)
  - `05E1014S.2021.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, json-stat2, 2021) (1218 bytes, SHA-256 ee1b985d1d79ddad81695208756a1e5f83db674624621b074d6f7bc15bf1c752)
  - `05E1014S.notes.en.px` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E1014S.px (POST, px, 2011) (5782 bytes, SHA-256 31d68cd80d1647b9e04369bb37d711b1bbe486a4ebfa5ab80b72659194541361)
  - `05E1014S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (914 bytes, SHA-256 b6be7ecdb48492bdd70f0ce811ce99e615435c0192e3506fa5ffa0cbd328f2c8)
  - `05E1014S.2011.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2011) (1209 bytes, SHA-256 58a2408bfe5a30479fafff2a9fe5e19462e24b6e0f56ef6155c707b8ace36aed)
  - `05E1014S.2016.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2016) (1211 bytes, SHA-256 814cf46d05b24bf3eac5b7523343da4bc0794da225fbef410b11193baebdf59a)
  - `05E1014S.2021.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, json-stat2, 2021) (1214 bytes, SHA-256 624a1f8affac71e9dc053e17e5c1c1094fb1970eda4af6a6b4868806edd36bfa)
  - `05E1014S.notes.sl.px` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E1014S.px (POST, px, 2011) (5782 bytes, SHA-256 31d68cd80d1647b9e04369bb37d711b1bbe486a4ebfa5ab80b72659194541361)
  - `05C2002S.2011.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2011) (1231 bytes, SHA-256 8fe9269aaa07ec9cec2af04f6161b1998080b83424b43f65de0a7e6f558e35ff)
  - `05C2002S.2016.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2016) (1231 bytes, SHA-256 3ee3b1e7c28f2ce66055e9594efc04b6bebbb8d183145dc378811997573e8fda)
  - `05C2002S.2021.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C2002S.px (POST, json-stat2, 2021) (1231 bytes, SHA-256 c9897099df55fb2cd269a78eccf093843b230bc6929ac686da7f5fc79df20132)
  - `05C4004S.2011.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2011H1) (7983 bytes, SHA-256 8b6785abb252253c4a25552df55403cc4ca932961e5c22664519eea336c3fdf9)
  - `05C4004S.2016.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2016H1) (7955 bytes, SHA-256 b49da26be15aee5b57a737d3961188105be058a0f137aa7cb6cefdd41a055c91)
  - `05C4004S.2021.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05C4004S.px (POST, json-stat2, 2021H1) (7955 bytes, SHA-256 b3db861e4495e84d924980552b193c4eca8e5275125a77263375ebbff235a276)
