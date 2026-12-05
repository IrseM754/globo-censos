# FSO — STATPOP: permanent resident population by canton and country of birth, 31 December 2025

- **API**: FSO PxWeb, https://www.pxweb.bfs.admin.ch/api/v1/en/px-x-0103010000_425/px-x-0103010000_425.px (table `px-x-0103010000_425`, "Permanent and non permanent resident population by Year,
  Population type, Canton, Sex, Marital status, Citizenship and Country of birth"); data and labels in English (`en`), German (`de`)
  metadata kept for the original category names.
- **Download date**: 2026-12-05
- **Licence / terms**: FSO terms of use; the FSO's published data tables carry the code OPEN-BY ("Open use. Must
  provide the source"), but the PxWeb table itself states no terms. Source to cite: Federal Statistical Office
  (FSO), Population and Households Statistics (STATPOP). Raw files are not versioned (regenerate with
  `pipeline/download_bfs_switzerland_birth.py`).
- **Reference year**: 2025, the newest in the table on the download date (permanent resident population on
  31 December 2025; register-based, not a sample).
- **Extract** (`birth.json`, JSON-stat 2): year = 2025, population type = permanent resident population,
  citizenship = total, sex = total, marital status = total, every canton row (Switzerland, the 26 cantons, "No indication") and every
  country of birth (total, Switzerland, each country, "Not attributable according to current borders",
  "No indication").
- **Files**:
  - `px-x-0103010000_425.meta.en.json` (9182 bytes, SHA-256 dcf77e31697713335bb2e9029238c3dd1404332234d05e848077337360c7d7c9)
  - `px-x-0103010000_425.meta.de.json` (9418 bytes, SHA-256 37ebe4f95e60b7453e91f48113c39002be167f2f5567a69dbc0d014f14c79c79)
  - `birth.json` (25815 bytes, SHA-256 f7511f8fb7f75e471f69058309b7e9c170780faeb589201423e6eab1e228e67e)
- Transform: `pipeline/transform_bfs_switzerland_birth.py`.
