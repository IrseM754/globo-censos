# NSI — Census 2021: ethnocultural characteristics (National Statistical Institute, Bulgaria)

- **URLs** (linked as "Census2021_Ethnocultural characteristics_EN/BG.xlsx" from https://www.nsi.bg/en/statistical-data/151/1349 and https://www.nsi.bg/bg/statistical-data/151/1349):
  - https://www.nsi.bg/en/file/download/b6f1e478976849e217a6370d9d41c379f7c75b8c
  - https://www.nsi.bg/file/download/d6bebedae9d8dc7824e050bfc47124b402d9129b
- **Download date**: 2026-11-19
- **Licence**: NSI "License to use statistical information" (https://www.nsi.bg/en/pages/license-to-use-statistical-information-produced-and-disseminated-by-the-national-statistical-institute-485): free reproduction, dissemination and
  use, including commercial, indicating the source (Source: National Statistical Institute, Census 2021), but
  "You may not disseminate derivative or collective works". Treated as a restrictive licence (CLAUDE.md):
  the data are shown citing the source, the raw workbooks are **not versioned** (regenerate with the script),
  and a permission request is listed for Phase 7.
- **Reference year**: 2021 (census reference date 7 September 2021).
- **Sheets used** (identical layout in both editions):
  - `1` Population by ethnic group, total for the country (extended nomenclature, 19 groups + residuals)
  - `2` Population by ethnic group, statistical regions, districts and municipalities -> `ethnicity`
  - `3` Population by mother tongue, statistical regions, districts and municipalities -> `mother_tongue`
  - `4` Population by religious denomination, statistical regions, districts and municipalities -> `religion`
  Rows are coded by EKATTE: BG (country), BG3/BG4 (NUTS1), BG31... (NUTS2), 3-letter district codes
  (oblasti = NUTS3), 5-character municipality codes (= GISCO LAU 2024 `BG_<code>`). "-" means zero.
  Ethnicity, mother tongue and religion were voluntary questions; the published residual categories
  "Cannot determine", "Don't want to answer" and "Unknown" (persons added from administrative sources with no
  information in the registers used) are kept as published.
- **Labels**: `category` keeps the Bulgarian label (BG edition); the English label of the EN edition goes to
  the .labels_en.json sidecar read by `build_categories.py`.
- **Files** (not versioned):
  - `Census2021_Ethnocultural_characteristics_EN.xlsx` (77743 bytes, SHA-256 1aa87b451960b66a90f815d3d5681ec902c66e949502ebe18c385f7c21cd93b8)
  - `Census2021_Ethnocultural_characteristics_BG.xlsx` (78912 bytes, SHA-256 1137325b3c57549faa6d130f5c07dd561d4fdf59aaf7add73ab441faa889054e)
- Transform: `pipeline/transform_nsi_bulgaria.py`.
