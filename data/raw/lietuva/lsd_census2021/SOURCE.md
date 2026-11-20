# Statistics Lithuania (State Data Agency) — Population and Housing Census 2021

- **API**: SDMX 2.1 REST web service of the Official Statistics Portal, https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml (`/datastructure/LSD/<id>?references=children`
  = structure and codelists with Lithuanian and English names; `/data/<dataflow>` = SDMX-ML 2.1 generic data).
  The portal pages (osp.stat.gov.lt) answer Cloudflare 403 to scripts; the web service is open.
- **Download date**: 2026-11-20
- **Reference date**: census of 1 January 2021 (register-based census).
- **Licence**: not verified — the licence/terms page is on the portal, which is not reachable from scripts.
  Figures are shown citing the source: State Data Agency (Statistics Lithuania), Population and Housing Census 2021.
  **Raw files not versioned** (CLAUDE.md): regenerate with `pipeline/download_lsd_lithuania.py`.
- **Files**:
  - `GBS010301.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010301?references=children (44834 bytes, SHA-256 df40c37654c473d5ebd66bc42641e9f0257012c8e4671f813046a0bc2d7b1238)
  - `S3R778_GBS010301.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010301 (14953447 bytes, SHA-256 f446888f2a27d1f23ecbcb657d30ff4263bbca0fa31f5d113a4bc07bfe382638)
  - `GBS010503.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010503?references=children (31414 bytes, SHA-256 996fc45890f99226f81ed525ae52db925e33ddebfcdb3c6d6226c11a22002692)
  - `S3R778_GBS010503.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010503 (54742 bytes, SHA-256 d2addccfb8a4346cceb9831ed03fe5cc18c13ffb71fadbb075b66d3e853b75f2)
  - `GBS010509.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010509?references=children (38794 bytes, SHA-256 7f93bb21d9db0913091db43618bbee6caba67e92d3b000146e9a90ac5d7426bf)
  - `S3R778_GBS010509.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010509 (290646 bytes, SHA-256 cbc3c764dd0bf52175dd7422f7eff95f7c45f7d39411017e7d6f41b695eb9212)
  - `GBS010306_1.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/GBS010306_1?references=children (40717 bytes, SHA-256 c22acc229982d0ca8ba69a7d986f21f8cee63980290435a562b3f8ccbdd98183)
  - `S3R778_GBS010306_1.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R778_GBS010306_1 (1328158 bytes, SHA-256 8a06fac7ec7b34b2d5b441a02aa829ee262818cbd28ce4b330ef146818ea4793)
- **Variables used** (transform: `pipeline/transform_lsd_lithuania.py`; year 2021 only):
  - S3R778_GBS010301 ethnicity (6 named ethnicities, "Other", "Not indicated") by administrative territory, age group
    and sex -> `ethnicity`: sex = total, summed over the 19 age groups (the table has no age total).
  - S3R778_GBS010503 ethnicity, country only, extended nomenclature (58 named ethnicities, "Other", "Not indicated")
    -> `ethnicity` for the country (finest published partition, as for Bulgaria).
  - S3R778_GBS010509 mother tongue (8 languages, "Two mother tongues", "Other") -> `mother_tongue`.
  - S3R778_GBS010306_1 religion (15 religious communities, "Not any", "Not indicated", "Other") -> `religion`.
  Cells flagged `konfidencialus` (confidential data) -> residual "Not published (confidential)" = published total
  minus the published categories (QUESTIONS.md Q16 = B); `nebuvo` (category not applicable) = 0.
- **Geography**: territory codes of codelist SavivaldybesM1411: `00` Republic of Lithuania -> NUTS0 LT (and NUTS1 LT0
  is not in the catalogue), `LT01`/`LT02` -> NUTS2, counties `01`-`10` -> NUTS3 (by name, checked against the
  official LAU 2024 -> NUTS 2024 correspondence of their municipalities), the 60 municipalities -> GISCO LAU 2024
  `LT_<code>` (same codes; names checked).
