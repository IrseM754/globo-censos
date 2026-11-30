# Statistics Finland — Population structure (vaerak): population on 31 December by language, citizenship, country of birth and religious community

- **API**: Statistics Finland StatFin PxWeb, https://pxdata.stat.fi/PxWeb/api/v1/{lang}/StatFin/vaerak/<table>.px; English (`en`) data and metadata, Finnish (`fi`) metadata kept for
  the Finnish labels.
- **Tables** (year = 2025, sex = total, age = total; every other dimension in full, JSON-stat 2; `11re`/`11rf`:
  total population by municipality on 31 Dec 2023 in the 2026 division and in that year's own division, used to
  find the municipalities changed by mergers since the LAU 2024 reference date):
  - `11rm` year 2025: Population 31.12. by Area, Language, Sex, Year and Information
  - `11rl` year 2025: Population 31.12. by Region, Language, Age, Sex, Year and Information
  - `11rh` year 2025: Population 31.12. by Area, Nationality, Sex, Year and Information
  - `11rq` year 2025: Population 31.12. by Area, Country of birth, Sex, Year and Information
  - `11rv` year 2025: Population 31.12. by Area, Background country, Sex, Year and Information
  - `11rx` year 2025: Population 31.12. by Religious community, Sex, Age, Year and Information
  - `11re` year 2023: Population 31.12. by Area, Age, Sex, Year and Information
  - `11rf` year 2023: Population 31.12. by Municipality, Year, Sex, Age and Information
- **Download date**: 2026-11-30
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0), per Statistics Finland's terms of use
  (https://stat.fi/en/about-us/get-to-know-statistics-finland/legislation/terms-of-use). Source to cite: Statistics Finland, Population structure. Raw files versioned.
- **Reference year**: 2025 (population on 31 December 2025; register-based full count, Population Information
  System, not a sample). Regional division of 1 January 2026.
- **Confidentiality**: language by municipality, citizenship and country of birth cells with fewer than 10 persons
  (language) or small counts are published as "..." (null value in JSON-stat).
- **Files**:
  - `11rm.meta.en.json` (9820 bytes, SHA-256 8c3f0c210a81ac5f34ad0ef62d051bdbec78e8457988879b21f4eacbef067305)
  - `11rm.meta.fi.json` (10012 bytes, SHA-256 a501df3df381bbea65c569d88c38c7d9b4c796aa977f4ceedd931b9c95d82259)
  - `11rl.meta.en.json` (4928 bytes, SHA-256 40c190fd03a4451a3899553db7b0590e70d7be25e8f8e3bbc0aca218c96820d0)
  - `11rl.meta.fi.json` (5082 bytes, SHA-256 f8683d96298f08d639554669c269265d87c797853d14d63f3493013ea12cf4d1)
  - `11rh.meta.en.json` (10678 bytes, SHA-256 5a5cdd9cf5d045c2da6f4dfe20d1bf3db31c8c32b54cf792aa39d51f052a15a5)
  - `11rh.meta.fi.json` (10806 bytes, SHA-256 f65f83a79491c94e49d803279f208c58c97c61df45ce9bc2ffe982b754b3abef)
  - `11rq.meta.en.json` (10685 bytes, SHA-256 30a957e666418b21c84bfbdad42e226ae58a03ed974910ac19898e375c036f95)
  - `11rq.meta.fi.json` (10812 bytes, SHA-256 fdfe805f2d9114af4da454059028cff9c7695e3e97b9a430fdc33c1184719b79)
  - `11rv.meta.en.json` (10687 bytes, SHA-256 6bd63f052bb5e203fe0161b1aa6e7576afe5cfcda2ace2639a5e0f310511542c)
  - `11rv.meta.fi.json` (10802 bytes, SHA-256 3c76047eec846bf83975a6567c1a931302c122c39d8c3df195b84392e47af869)
  - `11rx.meta.en.json` (1886 bytes, SHA-256 95f59bde8c5cc35ac87eca954099e0ecea80f7752c5b97b94ef22418cff42871)
  - `11rx.meta.fi.json` (1929 bytes, SHA-256 94e79ea1cdf7cfc4c88d3ba0dc2d05679341a821158594aa02d4b3c79dc119c2)
  - `11rm.2025.json` (918976 bytes, SHA-256 b3942b13e70f27bdcea8bee9d062e29525bc30058c79534dbcf8058700fbc7ab)
  - `11rl.2025.json` (18791 bytes, SHA-256 24725d0cded0c387dac65ffc86ce98b0b172115c0bb0065bf73388337322994b)
  - `11rh.2025.json` (1147647 bytes, SHA-256 dd69bfc2a577b34eec0e9cb453b0290114fa31ff68ade0bda5c8bde93eba8ff0)
  - `11rq.2025.json` (1131366 bytes, SHA-256 76ad1717c14e6ba2b85be3dec753009c55b35ad8c0604d9bbfb85cef28698da5)
  - `11rv.2025.json` (1135309 bytes, SHA-256 6d9d5367263123a15ddfce73432715b1239291807c7bc9c2bf321ca306c43411)
  - `11rx.2025.json` (4180 bytes, SHA-256 ea55b704e676cf672885c61bff546b0c9042f1495f4f17eca6c8eb435262d524)
  - `11re.meta.en.json` (8280 bytes, SHA-256 e2ceae6c3f74452f29181cc040551ad448c4b06f96a6661acaa44a120b8a6266)
  - `11re.2023.json` (14118 bytes, SHA-256 252bf309d638539d407e520e4edd98224c2299eff383fadf7001331ada0a3d47)
  - `11rf.meta.en.json` (10787 bytes, SHA-256 1f123b37015c8a7e6d782a1bfc364fb55adc743aa27215d9bec01a2dc8174cc3)
  - `11rf.2023.json` (21305 bytes, SHA-256 2fbaf85272b8a9215795b1b8ea9368fccd9b01e0cf710aaaf01d827302d78449)
- Transform: `pipeline/transform_statfi_finland.py`.
