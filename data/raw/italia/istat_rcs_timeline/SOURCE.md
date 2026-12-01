# ISTAT — Popolazione residente per cittadinanza o paese di nascita (demo.istat.it, RCS), older years

- **Page**: https://demo.istat.it/app/?i=RCS&l=it; files `https://demo.istat.it/data/rcs/Dati_RCS_<cittadinanza|nascita>_<year>.zip`, same content as `../istat_rcs/`.
- **Years**: 2006, 2011, 2016, 2021 (resident population on 1 January, Italian citizens included), each in the municipalities and
  provinces of that year.
- **Country names**: ISTAT SITUAS report 466 valid on 1 January of each year (`<year>/situas_paesi_esteri_<year>.json`).
- **Administrative changes**: ISTAT SITUAS report 129, «Variazioni amministrative e territoriali dei comuni dal 1991»
  (https://situas.istat.it/web/#/home/in-evidenza?id=129&dateFrom=1991-01-01; API `https://situas.istat.it/ShibO2Module/api/Report/Spool/1991-01-01/129`, POST, every row): one row per change and municipality (extinctions, creations, mergers,
  transfers of territory, changes of province, renumbering, name changes) with the related municipality, codes and
  effective date (`situas_variazioni_comuni.json`, 2356 rows).
- **Download date**: 2026-12-01
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes (https://www.istat.it/note-legali/);
  source: Istat, demo.istat.it and SITUAS. Raw files versioned.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
  - `2006/Dati_RCS_cittadinanza_2006.zip` (1580018 bytes, SHA-256 4ecab62d133b2b5e82678680a4342dff53b7e0cfc9cfc36c11a576a06cc09e51)
  - `2006/Dati_RCS_nascita_2006.zip` (2086461 bytes, SHA-256 d4033407a2f4e4c5d6d2a7de0d07bd003e3d87a5b8b56b72256c421b243ad066)
  - `2006/situas_paesi_esteri_2006.json` (90112 bytes, SHA-256 0e789736aa65b466d44231d994bef93f54f33c3c6fa44dac291a967b7f6c7b0c)
  - `2011/Dati_RCS_cittadinanza_2011.zip` (1703537 bytes, SHA-256 1bb4c784000258b5958875605f2fd7c563b6c344997ff47d80ebe6831e8e2caf)
  - `2011/Dati_RCS_nascita_2011.zip` (2258421 bytes, SHA-256 6392d1e791d0bbb3384c8d07e7b53bd7c46cca645c969d3c4d300b4d9acd9fa9)
  - `2011/situas_paesi_esteri_2011.json` (90710 bytes, SHA-256 a0b0f2962c4c2580653a39a618627c6c5529d6a610b77e722c4b2d5ff96e16e8)
  - `2016/Dati_RCS_cittadinanza_2016.zip` (1718752 bytes, SHA-256 78b010252ebc830085a56aae251c0b037845829557b4abba9cef787a824dbd36)
  - `2016/Dati_RCS_nascita_2016.zip` (2379567 bytes, SHA-256 916b67250a93226e06a2fe630dbfff2d1a67f47bf7d2582824df0cdb4cad76ad)
  - `2016/situas_paesi_esteri_2016.json` (91039 bytes, SHA-256 853bd76c271002ad370ff331a5d8bdee36335783914c57f505366a31bd83c5c3)
  - `2021/Dati_RCS_cittadinanza_2021.zip` (1869659 bytes, SHA-256 ee4595be24351e3b6244eb64d93776b51bb24db893263c387cac353e1a20f9b6)
  - `2021/Dati_RCS_nascita_2021.zip` (2507789 bytes, SHA-256 ee83d629c3a779d7b9f8e7964152c0540b2c4cd603e7fd89ec3c58e2cd16931c)
  - `2021/situas_paesi_esteri_2021.json` (90888 bytes, SHA-256 b0093db6f9882c7bf47f6fa92a73fcda11bb818690544a17ab105db2bcb66cdb)
  - `situas_variazioni_comuni.json` (1707001 bytes, SHA-256 d0ae840c8001be7dc1f2962bb71c014b8de1903a465c7a66f24f89a097d711ce)
