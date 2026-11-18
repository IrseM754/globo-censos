# MakStat — Census of Population, Households and Dwellings 2021 (State Statistical Office of the Republic of North Macedonia)

- **API**: MakStat PxWeb, https://makstat.stat.gov.mk/PXWeb/api/v1/{en|mk}/MakStat/Popisi/Popis2021/ (database "Population Census 2021"); English (`en`) and Macedonian (`mk`).
- **Download date**: 2026-11-18
- **Licence**: SSO terms of use — see QUESTIONS.md Q15 (to be confirmed). Source cited as: State Statistical Office
  of the Republic of North Macedonia, Census of Population, Households and Dwellings 2021.
- **Raw files not versioned** (no reuse licence found; QUESTIONS.md Q15, CLAUDE.md): regenerate with `pipeline/download_makstat_north_macedonia.py`. Only aggregated figures are shown, citing the SSO.
- **Reference year**: 2021 (census reference date 31 August 2021).
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with
  sex = total and age group = total; regenerate with `pipeline/download_makstat_north_macedonia.py`):
  - `T1008P21.meta.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1008P21.px (2228 bytes, SHA-256 c47863d8bc57e0cf55e6f774a1e003dd003d363b03ce99f9763bfe8433ad2ed7)
  - `T1008P21.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1008P21.px (POST, json-stat2) (8899 bytes, SHA-256 0df6fb47e7ad8f0b9d96167e5365e5df41be30184fc2ebcc029da075a5094718)
  - `T1008P21.meta.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1008P21.px (3174 bytes, SHA-256 8fdc145ef4de0a6cb8bfd33c2fdf682142e78441f60debe8941c09691be8879c)
  - `T1008P21.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1008P21.px (POST, json-stat2) (9887 bytes, SHA-256 f3ff09c7d555efe3c3f3f6b5885bc7879329b9cefe52101cc5b6bb334ff90332)
  - `T1012P21.meta.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1012P21.px (2327 bytes, SHA-256 3c6fe4eb47eead88f16c6d26ebcfe0584d129242f67bf01f2123c182d5ceb5f7)
  - `T1012P21.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1012P21.px (POST, json-stat2) (10795 bytes, SHA-256 f7b09029eb592e367f9ba464bdb007ebef537c7c64f1c40818131b1fbcdcab3e)
  - `T1012P21.meta.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1012P21.px (3372 bytes, SHA-256 7b36e23ad4af774b60b510b512f0f9dd320c9b71d2c0f7912df6dd4dd56fb85f)
  - `T1012P21.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1012P21.px (POST, json-stat2) (11883 bytes, SHA-256 32b503712c8c21e11bd80c5c3899ad9560c48c24ffdc7406fe53f743b0bca840)
  - `T1015P21.meta.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1015P21.px (2236 bytes, SHA-256 7e744800747d75efca1049f73e481df23210e60fe242e7d2a5edc1e9ebc5a0bf)
  - `T1015P21.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1015P21.px (POST, json-stat2) (9580 bytes, SHA-256 4ba26854bd22e5b2ffdc12ac6149c2a8a701d7988b9f57827434b9620a3b1c67)
  - `T1015P21.meta.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1015P21.px (3157 bytes, SHA-256 aa7ad7b1e869d28a6f549369384d1c1d86201c1fa2e7013b5b7eacc8304874e1)
  - `T1015P21.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/EtnoKulturniKarakteristiki/T1015P21.px (POST, json-stat2) (10534 bytes, SHA-256 e01daa1847b0a35273cafcfa45469bd9ec67e3ee032d205768291a884e114179)
  - `T1016P21.meta.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieSet/T1016P21.px (957 bytes, SHA-256 c85c495fa1d49b022ab09c87b8f0c3179f1950b7afebecc66a4c452d14e0f664)
  - `T1016P21.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieSet/T1016P21.px (POST, json-stat2) (1635 bytes, SHA-256 bfb03ce7ab349aee2eb7e7ef80faae3a92345c090bb88f7af057efedb0cac6b2)
  - `T1016P21.meta.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieSet/T1016P21.px (1469 bytes, SHA-256 1e990900f129847f82d48f2b0294a0c5a0e6a04094603bdcff07db4609cae07f)
  - `T1016P21.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieSet/T1016P21.px (POST, json-stat2) (2172 bytes, SHA-256 30c3a2842e45a88e5e719b6f18555a045905bceae07ce7d8e618fb1a97796bb7)
  - `T1021P21.meta.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/Drzavjanstvo/T1021P21.px (2465 bytes, SHA-256 61a5d15cebd159296b83a86d2ee4b002aac00278a3a056ca78ce913cbbfc2391)
  - `T1021P21.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/Drzavjanstvo/T1021P21.px (POST, json-stat2) (5598 bytes, SHA-256 1a236505678d48931517b6403b5187bf0c4ead10c8d0e2b2663f732695cb1b09)
  - `T1021P21.meta.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/Drzavjanstvo/T1021P21.px (3464 bytes, SHA-256 215abf7b65a9e59dcaa130f971396299d8f8bcf3d49ee439edd978f81b7877bf)
  - `T1021P21.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/Drzavjanstvo/T1021P21.px (POST, json-stat2) (6655 bytes, SHA-256 b59989f93626132cae1265e0c7c74d3dbec1a428f203f1e02c3040e14e9fe9ea)
  - `T1059P21.meta.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/Demografija/T1059P21.px (2583 bytes, SHA-256 d4450b311a1fe4d895b9e8d9aafc1c2019717fdc0b176e6afdf87359b32d7e80)
  - `T1059P21.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/Demografija/T1059P21.px (POST, json-stat2) (6430 bytes, SHA-256 1757a55cec3c9b27aafbc17075b9495cee7e38bfb24bcb33c4c65f0d4f4b72ec)
  - `T1059P21.meta.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/Demografija/T1059P21.px (3526 bytes, SHA-256 d8ee308cd25b3e79658f64c18ec0d39646dccf618918ac5ef073286cac81470e)
  - `T1059P21.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/Popis2021/NaselenieVkupno/NaseleniePopis2021/Demografija/T1059P21.px (POST, json-stat2) (7428 bytes, SHA-256 9558f3cbe8323a7c2861eca7a32d27c3099d48d4d33e7afad5ee207c9143c32d)
- **Variables used** (transform: `pipeline/transform_makstat_north_macedonia.py`):
  - T1008P21 ethnic affiliation -> `ethnicity`
  - T1012P21 religious affiliation -> `religion`
  - T1015P21 mother tongue -> `mother_tongue`
  - T1016P21 language usually spoken in the household -> `language_at_home` (country level only)
  - T1021P21 citizenship (status) -> `citizenship`
  - T1059P21 place of birth -> `place_of_birth` (born in North Macedonia / another country / unknown; the three
    sub-items of "born in the Republic of North Macedonia" are a breakdown of that item and are not used)
- **Note**: the 2021 census includes the category "Persons for whom data are taken from administrative sources"
  (residents not enumerated in the field, counted from registers, without ethno-cultural data); it is kept as published.
- **Geography**: the tables give the Republic, the City of Skopje and the 80 municipalities; there is no statistical
  region (NUTS 3) breakdown. The Republic row is used for NUTS0 MK and NUTS2 MK00 (same territory). The 8 statistical
  regions (NUTS3 MK001-MK008) are **aggregated from the 80 municipalities** (exact sums of published counts): each
  municipality is matched by its Macedonian name to its GISCO LAU 2024 unit and assigned to its region with Eurostat's
  official LAU 2024 -> NUTS 2024 correspondence (`data/boundaries/LAU2024.nuts2024.csv`); the City of Skopje row
  (aggregate of 10 municipalities) is not used. T1016P21 is country-only, so it has no regional data (QUESTIONS.md Q15 = C).
