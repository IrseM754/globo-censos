# INSTAT — Population and Housing Census 2023, tables by prefecture (Institute of Statistics, Albania)

- **Database**: INSTAT PX-Web, Census 2023 → Census by prefecture (folder `Census_Qark`) and Census (folder `Cens`, Albania):
  https://databaza.instat.gov.al:8083/pxweb/en/DST/START__Census2023__<folder>/<table>/
  (the PX-Web JSON API is disabled; the tables are downloaded through the web form, all values selected,
  as JSON-stat: `pipeline/download_instat_albania.py`)
- **Download date**: 2026-11-19
- **Licence**: not clear. A 2026 INSTAT answer to a user request (https://www.instat.gov.al/media/iamnky2f/pergjigjet-prill-2026.docx; see also the dissemination
  policy guideline, https://www.instat.gov.al/media/nvfpwhqj/dissemination-policy-guideline.pdf) says its statistics may be used and shared free of charge with the source cited
  ("Source: INSTAT – Institute of Statistics, <title>, <year>"), but several INSTAT publications
  carry a notice requiring prior written permission for reproduction. Shown citing the source;
  **raw files not versioned** (CLAUDE.md; regenerate with `pipeline/download_instat_albania.py`);
  permission to be requested before launch (Phase 7). Source: INSTAT, Population and Housing Census 2023.
- **Reference year**: 2023 (census reference date 15 September 2023; results published 2024).
  Ethnicity, religion and language were voluntary questions; the published tables include the
  categories for no answer / not available.
- **Tables**:
  - `CENS_12.en.json`: 1.12 Resident population by ethnicity (ethnic and cultural affiliation) and sex, by prefecture (3802 bytes, SHA-256 743069a4c9628e715bb800d527ce406760b2a417ed0660e8d025d0af7576f7c8)
  - `CENS_12.sq.json`: 1.12 Resident population by ethnicity (ethnic and cultural affiliation) and sex, by prefecture (3848 bytes, SHA-256 b63b930a3a452607cec3692cdca88c1f0a373e54419f8f0ef86d6b2267637d0b)
  - `CENS_13.en.json`: 1.13 Resident population by religion and sex, by prefecture (3543 bytes, SHA-256 205195651f380e2c0271d8f641ae2f199e6f5250ca5d671de5e2d6b1751061fd)
  - `CENS_13.sq.json`: 1.13 Resident population by religion and sex, by prefecture (3575 bytes, SHA-256 5ad67feb3f4862494c3db84da8ef9996457b03eaaaa1055c62170f69e8d3ef2a)
  - `CENS_14.en.json`: 1.14 Resident population by language usually spoken at home and sex, by prefecture (2442 bytes, SHA-256 078b48a301bfd30e5d6d8f48083a603c33929bbdcc94077ecb855ee65b6e49bd)
  - `CENS_14.sq.json`: 1.14 Resident population by language usually spoken at home and sex, by prefecture (2470 bytes, SHA-256 bf7af1513c9af8c97ae89434126a479d37abb8ca6a0311ff006d23bcfddaca5d)
  - `CE14.en.json`: Resident population by ethnicity and sex, Albania (1438 bytes, SHA-256 e09731fe3caf82f3d7dc550be5cbb898c3d6c5889d4f059fb48e978c34b77ec4)
  - `CE14.sq.json`: Resident population by ethnicity and sex, Albania (1517 bytes, SHA-256 e5e0b6c0dc871bca6cc1869f0846af0e78936eb676e196ffb04d09f394cd3ac6)
  - `CE15.en.json`: Resident population by religion and sex, Albania (1399 bytes, SHA-256 79e484b6177dee93ba53239bbd6ed6dcccdb3dcc74064d3af255b22b02d226ba)
  - `CE15.sq.json`: Resident population by religion and sex, Albania (1441 bytes, SHA-256 decd49f36fde9dfb241d91dffa6047f9a52ec0547a755f5ebcfa6bd2448517b0)
  - `CE16.en.json`: Resident population by language usually spoken at home and sex, Albania (1073 bytes, SHA-256 fecf944f0fde45e04353b39685b26912001bd0d267a229c86676b747e8b2f415)
  - `CE16.sq.json`: Resident population by language usually spoken at home and sex, Albania (1111 bytes, SHA-256 6195fb80b2311fcf15f273e5f88f47e179228e4380cdfd62db95b10398c22f74)
- **Geography**: Albania and its 12 prefectures (qarqe) = NUTS 3 (NUTS2024 AL011–AL035); country = NUTS 0 (AL).
- **Files**: `<table>.<lang>.json` (JSON-stat, `en` English labels, `sq` Albanian labels; same codes).
- **Use**: `pipeline/transform_instat_albania.py` -> `data/processed/shqiperia_instat_census2023.csv`
  (sex = Total; `category` = Albanian label, English label in the `.labels_en.json` sidecar).
