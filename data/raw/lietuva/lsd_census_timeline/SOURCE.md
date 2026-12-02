# Statistics Lithuania (State Data Agency) — Population and Housing Censuses 2001 and 2011

- **API**: SDMX 2.1 REST web service of the Official Statistics Portal, https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml
  (`/datastructure/LSD/<id>?references=children` = structure and codelists with Lithuanian and English names;
  `/data/<dataflow>?startPeriod=2001&endPeriod=2011` = SDMX-ML 2.1 generic data, periods 2001 and 2011 only).
- **Download date**: 2026-12-02
- **Reference dates**: census of 6 April 2001 (critical moment 00:00) and census of 1 March 2011.
- **Geography**: administrative territories "from 2000" (codelist SavivaldybesM1411: country, NUTS 2 regions,
  10 counties, 60 municipalities), i.e. the units in force since the 2000 reform, the same as the 2021 census.
- **Licence**: not verified (as for the 2021 census; the licence page is on the portal, not reachable from scripts).
  Figures are shown citing the source: State Data Agency (Statistics Lithuania), Population and Housing Censuses
  2001 and 2011. **Raw files not versioned**: regenerate with `pipeline/download_lsd_lithuania_census_timeline.py`.
- **Files**:
  - `GBS010302.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010302?references=children (42825 bytes, SHA-256 4589f310d6896260354155563bb68e1da0bf8330c4badbd987c0f8dbfb78807c)
  - `S3R778_GBS010302.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010302?startPeriod=2001&endPeriod=2011 (9090666 bytes, SHA-256 c13dfc8f7d5c89b3d23a6ae2ffd667a10de9928a8e187da2b779102067e76ad7)
  - `GBS010503.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010503?references=children (31414 bytes, SHA-256 bb5620d7787c8b6a9ea52a37e0026aa1b7dd048a6d88bf9dae87664bc3ec50ab)
  - `S3R778_GBS010503.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010503?startPeriod=2001&endPeriod=2011 (37032 bytes, SHA-256 15d43a6b5fa81120e1cf3c7947efbe2608c77d39d7c6ea7e9292cb901e48e2c5)
  - `GBS010306_1.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010306_1?references=children (40717 bytes, SHA-256 f6d710fddc155f82bb408b06220edfbd94367fd223e34a6c7cf7390d3ce60d9f)
  - `S3R778_GBS010306_1.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010306_1?startPeriod=2001&endPeriod=2011 (870470 bytes, SHA-256 d56d511368422467bc14db6d5e509c0a4e54c4b21c0526d13bb578783af4f39f)
  - `GBS010105.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010105?references=children (40740 bytes, SHA-256 47e3aefef66afc453a57908277be587481092ee7c8eac29af1cd5b4b40a2c024)
  - `S3R778_GBS010105.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010105?startPeriod=2001&endPeriod=2011 (1692593 bytes, SHA-256 aac97d873f36ca2ac9f5c67ea8f3cb476cd41cd2762e9794e78757dd4caef011)
  - `GBS010104.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010104?references=children (42303 bytes, SHA-256 84035dba2c955b017851befda15a583b6a6c81f569441122cb005befa7790b2a)
  - `S3R778_GBS010104.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010104?startPeriod=2001&endPeriod=2011 (3051662 bytes, SHA-256 b1ef5f8862064ae7cb729ed873989248bb8929fa97072139d1dfaabe22ac8d97)
- **Use**: older census figures for the timeline (QUESTIONS.md Q84); transform:
  `pipeline/transform_lsd_lithuania_census_timeline.py`.
