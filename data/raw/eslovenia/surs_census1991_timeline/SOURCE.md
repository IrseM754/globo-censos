# SURS — Census 1991 figures republished on SiStat (ethnic affiliation, religion, mother tongue) (timeline)

- **Publisher**: Statistical Office of the Republic of Slovenia (SURS), SiStat database.
- **API**: https://pxweb.stat.si/SiStatData/api/v1/en/Data/<table>.px (PxWeb; whole table as JSON-stat 2; metadata
  in English `<table>.meta.json` and Slovenian `<table>.meta.sl.json`).
- **Tables**:
  - `05W1605S`: population by ethnic affiliation, Slovenia, censuses 1953-2002
  - `05W1606S`: population by religion and type of settlement, Slovenia, censuses 1991 and 2002
  - `05W1607S`: population by mother tongue, Slovenia, censuses 1991 and 2002
  - `0556502S`: population by ethnic affiliation, municipalities, census 1991
- **Download date**: 2026-12-03
- **Licence**: SURS data are published under Creative Commons Attribution 4.0 International (CC BY 4.0), as for the
  other SiStat sources of this project (see data/raw/eslovenia/surs_census2002/SOURCE.md). Source to cite:
  Statistical Office of the Republic of Slovenia.
- **Reference date**: census of 31 March 1991 (year "1991" of the comparison tables). The municipal table gives the
  1991 census by the 192 municipalities of the 2002 census.
- **Use**: 1991 figures for the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_surs_slovenia_census1991_timeline.py`.
- **Files** (size, SHA-256):
  - `05W1605S.json` (4232 bytes) — 5775a13db7ff99ca0f14faaf83ec7092dc72e5773a21e10ebfcbb2f1260b55c4
  - `05W1605S.meta.json` (1097 bytes) — 6a4d0caacde6652db5a8ff7a7fe7c4f2637df1b9eda738d42da1cca12576f225
  - `05W1605S.meta.sl.json` (1134 bytes) — add604d23e773f893ee3219b4cb37b1567774ca9a8f4c6d5062cb2c7fdf8f0b1
  - `05W1606S.json` (2258 bytes) — b565ff71b53603c2d4a198246728a54d096d1a21eac1fefd4e67ad79877a2d69
  - `05W1606S.meta.json` (874 bytes) — e45126bcf73a1a04bb1db5cda5ee1744bded88a7086eb552b646b1bd55a6cd51
  - `05W1606S.meta.sl.json` (899 bytes) — f709b0449e40f12e0396c3eef4e23e0f9c7cd7a35a6136067fb860ae5d610cb7
  - `05W1607S.json` (2178 bytes) — 3eaacd47706537971366376c3a59c7a45998d345e039e10b1f785bcae2acfd59
  - `05W1607S.meta.json` (924 bytes) — ef0378fb3d949ab393fa0eacd5aa7b580ad50c046b9db06af500015f64e2f128
  - `05W1607S.meta.sl.json` (960 bytes) — abea83e9fc68ad06a17608aba4b5242c4039adc72d5c03d2df6e60f2b566d965
  - `0556502S.json` (29833 bytes) — 1c842ba957ff715674bd677055d4b0bb1f6a91b519c62ca0bd3e931d9dfe628c
  - `0556502S.meta.json` (4272 bytes) — f078d75b8f7994ac8be7fb3b5094289f3f62ea8ee216e438155b5e73a5062156
  - `0556502S.meta.sl.json` (4309 bytes) — 737c79397ea2103d26dc8aec431f591e2229c7bf059754ff17ef687a6dd36f65
