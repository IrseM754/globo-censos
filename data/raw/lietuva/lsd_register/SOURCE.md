# Statistics Lithuania (State Data Agency) — resident population at the beginning of the year (population register)

- **API**: SDMX 2.1 REST web service of the Official Statistics Portal, https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml (`/datastructure/LSD/<id>?references=children`
  = structure and codelists with Lithuanian and English names; `/data/<dataflow>?startPeriod=2025` = SDMX-ML 2.1
  generic data from 2025 on). The portal pages (osp.stat.gov.lt) answer Cloudflare 403 to scripts; the web
  service is open.
- **Download date**: 2026-11-25
- **Dataflows** (indicator S3R167 "Resident population at the beginning of the year", annual population statistics
  of Statistics Lithuania based on the Population Register):
  - S3R167_M3010215_1 by ethnicity (10 named ethnicities, "Other ethnicities", "Not indicated").
  - S3R167_M3010216 by citizenship (35 countries, "Other countries", "Stateless", "Population with more than one
    citizenship", "Unknown"), age group and sex.
  - S3R167_M3010222 by country of birth (47 countries, "Other countries", "Unknown"), age group and sex.
  Whole country only (the tables have no administrative-unit dimension: `DS_REGIONAL` = N).
- **Reference date**: 1 January 2026 (latest year in the data). Shown as "population register, 1 Jan <year>"
  (QUESTIONS.md Q11, Q48), never as a census.
- **Licence**: not verified — the licence/terms page is on the portal, which is not reachable from scripts.
  Figures are shown citing the source: State Data Agency (Statistics Lithuania), Official Statistics Portal.
  **Raw files not versioned** (CLAUDE.md): regenerate with `pipeline/download_lsd_lithuania_register.py`.
- **Files**:
  - `M3010215_1.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/M3010215_1?references=children (22651 bytes, SHA-256 3d1c47f606768b776a4bdf0f8078d451da1196a5fcdb523a5e847df0290ea82d)
  - `S3R167_M3010215_1.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R167_M3010215_1?startPeriod=2025 (9422 bytes, SHA-256 5f0f1a5d3cbcd6c76463f206eda8722d4de353cbc73d13931022769d7e8d25c8)
  - `M3010216.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/M3010216?references=children (37336 bytes, SHA-256 17ce57a3db20f59fad67c373d9d1c23d14c12d2ac3d97e1221c222e5c83608a5)
  - `S3R167_M3010216.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R167_M3010216?startPeriod=2025 (14206461 bytes, SHA-256 9edc124029c563f99c0b48b20e979180065f15957dc5a64aed558b61bfd67251)
  - `M3010222.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/M3010222?references=children (39128 bytes, SHA-256 5cff6580596ca0decb67c28a63f0f0ff13179b948933bbac1fc2301871e0753d)
  - `S3R167_M3010222.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R167_M3010222?startPeriod=2025 (17687022 bytes, SHA-256 d655a0d3da80f165f1a00b85122998bb4be4e605a1a50065a3b388e0d28fb815)
- **Variables used** (transform: `pipeline/transform_lsd_lithuania_register.py`; latest year; sex = total, age =
  total, Human Development Index group = total): ethnicity -> `ethnicity`, citizenship -> `citizenship_country`,
  country of birth -> `country_of_birth`, for NUTS 0 LT. Cells flagged `konfidencialus` (confidential) -> residual
  "Not published (confidential)" = published total minus the published categories (QUESTIONS.md Q16 = B);
  `nebuvo` (category not applicable) = 0.
