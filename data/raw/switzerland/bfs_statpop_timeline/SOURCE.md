# FSO — STATPOP: permanent resident population by commune, citizenship and place of birth, older years

- **API**: FSO PxWeb, https://www.pxweb.bfs.admin.ch/api/v1/{lang}/px-x-0102010000_104/px-x-0102010000_104.px (table `px-x-0102010000_104`), English labels; same selection and chunks as `../bfs_statpop/`.
- **Years**: 2011, 2016, 2021 (permanent resident population on 31 December; register-based, not a sample).
- **Geography**: every year in the commune state of the table's latest year (the FSO recalculates past figures on
  today's communes), mapped like the newest year (LAU 2024 communes, CHMERGE2025 derived units).
- **Download date**: 2026-11-30
- **Licence / terms**: FSO terms of use (published data tables: OPEN-BY, "Open use. Must provide the source"); the
  PxWeb table states no terms, so raw files are not versioned (regenerate with
  `pipeline/download_bfs_switzerland_timeline.py`). Source to cite: Federal Statistical Office (FSO), STATPOP.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
  - `2011/citizenship.part01.json` (193387 bytes, SHA-256 09e416546e4462745ff23f2b2f7c5de007a6d4c46ff0e81e02f25e1f2629cbac)
  - `2011/citizenship.part02.json` (190996 bytes, SHA-256 d65597c6026a7d592ff547e066bd75184d3be281fec59e250101d8d1b149031e)
  - `2011/citizenship.part03.json` (191939 bytes, SHA-256 a1ef48dd5eba166577f0b947fd75846d813332afaceca4c8c8701f9596e2082a)
  - `2011/citizenship.part04.json` (190534 bytes, SHA-256 2d3e9f6a9d7fae96229bfb2ea1c8c71fd8687833e5b4a721d0727b73c11f06ad)
  - `2011/citizenship.part05.json` (189913 bytes, SHA-256 0648ff1e7d5ae90410f8ffa44f4c57d4be7f0d3e837d688c9c6f17b901f82153)
  - `2011/citizenship.part06.json` (156174 bytes, SHA-256 d3ad1a113f1f7892db1a138613f2739878ab08db618db60b4140adf5eda0f0c2)
  - `2011/birthplace.part01.json` (128994 bytes, SHA-256 c02566151406ee139fb464d0f2c72c045e8258a99ebd2d391cfe90bdf89ca3d6)
  - `2016/citizenship.part01.json` (194613 bytes, SHA-256 edbf2fe22044d5486fcd29dfa9cd06f54d23d32314f3e14b4c228bc114c98f6a)
  - `2016/citizenship.part02.json` (192109 bytes, SHA-256 edac6fae4f83a004cc5e2c0e89450bd556d9fd00150585ec3bde45fb1f3087ff)
  - `2016/citizenship.part03.json` (193021 bytes, SHA-256 0d888fb431ea018c9030247b4f30e8a366073d3dd3ceab5a3823d91b7a5af45e)
  - `2016/citizenship.part04.json` (191449 bytes, SHA-256 b9e8afbfc666eb13ba882482280fcbcf52477902fdfd1844174adde0745ae0e8)
  - `2016/citizenship.part05.json` (190479 bytes, SHA-256 fbc5a42ece1bb5595e0de0a35a1cb8124c350376a719432492adee61f8d634f7)
  - `2016/citizenship.part06.json` (156662 bytes, SHA-256 28aae3a63c61c10b8d00f06fe149b2a226c3a1c9b1c7becf101ee7c2c6a70aaf)
  - `2016/birthplace.part01.json` (129269 bytes, SHA-256 338c43e5a697c00a039e25b571024e764d1aa8604e096c3e80920100f69bedad)
  - `2021/citizenship.part01.json` (195320 bytes, SHA-256 5938921dd823588a59bee7be9329cd3ca6f9f0292226e585183ff706e8840bbd)
  - `2021/citizenship.part02.json` (192717 bytes, SHA-256 dc987bcca2deae33ed43ebf193851c6f3c22a04f0dda0cf825cc7adc8c251579)
  - `2021/citizenship.part03.json` (193726 bytes, SHA-256 ed33134177612ff8cfe78c6f0b1160e806b18518350c18a2d54a5ef7f39582a7)
  - `2021/citizenship.part04.json` (192110 bytes, SHA-256 32a12afc279b7c62802768aea335e95b0cd59ae74e0abbb61abb459c38be21c2)
  - `2021/citizenship.part05.json` (190674 bytes, SHA-256 4361b69c7e49903793d9ca339eaa8c299aec5b8a82fa4614a11880a948fef436)
  - `2021/citizenship.part06.json` (156958 bytes, SHA-256 7f4d94f0e81489d85139624e30c28e2b18aae0c95f148f419202f484ba6b76ef)
  - `2021/birthplace.part01.json` (129462 bytes, SHA-256 d69324a50b8a8208aee7f1309f61f1078a559c1dbae510b2d02767d2a46313ec)
