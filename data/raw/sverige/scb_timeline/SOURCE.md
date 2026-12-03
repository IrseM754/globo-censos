# SCB (Statistics Sweden) — population by country of birth and by foreign/Swedish background, 31 December, older years

- **API**: PxWeb v1, https://api.scb.se/OV0104/v1/doris/en/ssd/BE/BE0101/<table> (POST query, json-stat2), English edition.
- **Tables**: `BE0101E/FolkmRegFlandK` (population by region, country of birth and sex, 2000-2024),
  `BE0101Q/UtlSvBakgFin` (foreign/Swedish background, detailed division, by region, age and sex, 2002-2024: no 2000 or 2001)
  and `BE0101A/BefolkningNy` (population by region, marital status, age and sex, 1968-2024; only Sweden's total,
  region 00 with the other variables eliminated, used to check the national sum of the counties).
- **Selection**: both sexes, every age (summed in the transform), every region; years 2000, 2001, 2006, 2011, 2016, 2021 (each table only the
  years it publishes).
- **Regional division**: each year as of 1 January of the following year (SCB table note). 2000 and 2001: Knivsta (0330) is
  empty and included in Uppsala (0380); Heby (0331) is counted in Västmanland county (19), not Uppsala county (03).
- **Download date**: 2026-12-03
- **Licence**: CC0 (SCB open data).
- **Reference dates**: 31 December of each year (population register).
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125); the newest year comes from `../scb/`.
- **Files** (sha256):
  - `FolkmRegFlandK_2000.json` — 21800481ec3f8dbe915464c8249b7c8030724ea83e7549e030ce7a914f8a8c5e
  - `FolkmRegFlandK_2001.json` — d14fbf019098ac2d7917e12c9aabb1a572019f1c8fe7afeba30a1ea4c0f7a849
  - `FolkmRegFlandK_2006.json` — 5e1b3393bfdb066c2ca7f49d9aa307331988307fcbe361e698e296f8521e8e0b
  - `FolkmRegFlandK_2011.json` — 137af6c8f037986e632db7ffeee0b632e0b4ed9b9f66294edb1de1f4b12d6a2e
  - `FolkmRegFlandK_2016.json` — 5d2b1035c6ee80d5a4129acf279524b45f2f9cd09931b50d2485d11298e5aa52
  - `FolkmRegFlandK_2021.json` — 0896f613dd1a2cf5282e06fc3ed62c4e2a7d7b83668ef5d556f3d822b3d5d9b0
  - `UtlSvBakgFin_2006_1.json` — 35f5d615a8ed66d47281e6ca93b0e1f8d4739478a8da1125c2789aad5a98dd46
  - `UtlSvBakgFin_2006_2.json` — b9bad82f5d6fcaa769e51b8cf49e6d6a23b664a531c5b18215adbf8467d18d72
  - `UtlSvBakgFin_2011_1.json` — b3bb16a01808101fc0c8fc0c7b031d5750742a6839ce6101d218ab3138de66fe
  - `UtlSvBakgFin_2011_2.json` — c6ff27c6d64760a2b7efd3af6b401e2aa04c3528741c14c75b369f18b247312d
  - `UtlSvBakgFin_2016_1.json` — e652685ca91090d01046bf026cb53f169ebbfd9abd3faf702748f079bf919cee
  - `UtlSvBakgFin_2016_2.json` — 643fe5ac74be04911994bf1aa1f0e3567362fd3cc1f2447462b826369b3ca9ca
  - `UtlSvBakgFin_2021_1.json` — f1ce0c49e7d0999d6be84470c4e2e74b1ff9e56d15dd191fc550a00ee7e771ad
  - `UtlSvBakgFin_2021_2.json` — f310b9ab90a160c5388797a662f96d71058baf15b8b0e15e5bd2508f258d7aa5
  - `BefolkningNy_total.json` — 1ae6907b695fb70fe409d280893bdcc5b7ce93bbfb02523b255a992595918415
