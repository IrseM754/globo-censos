# Statistics Portugal (INE) — resident population by nationality and by birthplace, annual estimates 2025

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal), database (BDD).
- **Indicators**:
  - 0006029 — Resident population (No.) by Sex, Age group and Nationality (País); Annual - Statistics Portugal, Annual estimates of resident population, last updated 2026-06-22
    (https://www.ine.pt/xurl/indx/0006029; metadata https://www.ine.pt/xurl/metax/0006029).
  - 0006031 — Resident population (No.) by Sex, Age and Birthplace; Annual - Statistics Portugal, Annual estimates of resident population, last updated 2026-06-22
    (https://www.ine.pt/xurl/indx/0006031; metadata https://www.ine.pt/xurl/metax/0006031).
  - 0012903 — Resident population (No.) by Place of residence (NUTS - 2024), Sex and Age; Annual - Statistics Portugal, Annual estimates of resident population, last updated 2026-06-22
    (https://www.ine.pt/xurl/indx/0012903; metadata https://www.ine.pt/xurl/metax/0012903).
- **API**: https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd=<indicator>&Dim1=S7A2025&Dim2=PT&Dim3=T&Dim4=T&lang=PT|EN (JSON, no key);
  metadata https://www.ine.pt/ine/json_indicador/pindicaMeta.jsp?varcd=<indicator>&lang=EN.
- **Selection**: Portugal, both sexes (HM), all ages (Total), every nationality / birthplace category, year 2025
  (newest year). For 0012903 (total population by place of residence, used only for the separate population
  field): every published place of residence (Portugal, NUTS 1, NUTS 2 of NUTS 2024), both sexes, all ages, no Dim2
  filter in the API call.
- **Download date**: 2026-11-28
- **Reference date**: 31 December 2025 (annual estimates of resident population; from 2021 onwards based on
  administrative sources, series revised in June 2026).
- **Licence**: INE's terms of use of its portal and database, which ask for the source to be cited ("Fonte: INE");
  the terms page could not be read by script during the download (the portal answers scripts with an anti-bot
  check), so the exact terms are to be confirmed (Phase 7). The figures are shown citing INE.
- **Files** (SHA-256):
  - `0006029.meta.json` — 2299ec8982678e764b8a4a4d49d6cfd9a3caccfecf4c2d324abf5eef24d12d34
  - `0006029.PT.json` — 9b77ec5af126a189616ba7a337d8f3bc6ce0ea38bf8ea4c71fea0508b3177485
  - `0006029.EN.json` — aa36382c4a1d692a4d50d833ddc0d073a3f0b865cfe126daf7aa6b7abd1d05ba
  - `0006031.meta.json` — 2345dd3c9719c19e3c59f83c8b8bdbe3f862e702f740fc62f9a294d69989e57b
  - `0006031.PT.json` — 7ebe30809c266c686c9d9ac9d8c1c4ea659aa711576feb660450f9e8d143484a
  - `0006031.EN.json` — 16ef77c69cd2cb7f6be99991190d8d1fb4124bd014a2a40a4b4ebbaa29a18279
  - `0012903.meta.json` — c2c0e43b5394726f848ba4f6f5aa845a7104524a77052cf904788b39cb8bb34c
  - `0012903.PT.json` — dc5104458daf544d5356083593c0c61c10e41bf592b2af0cdeee27dab6788f16
  - `0012903.EN.json` — 54e7196da6c0ce8b116e2aaf648cbb460dca415f1a8c2172714e4e467a6a98a6
