# SSB (Statistics Norway) — foreign-born population by country of birth, 1 January 2026

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank.
- **Table**: 05185 — Foreign-born, by sex, country background (https://www.ssb.no/en/statbank/table/05185/)
- **API**: PxWeb v0, https://data.ssb.no/api/v0/en/table/05185 (POST query, json-stat2), English edition.
- **Selection**: `05185.json` every country background, sex eliminated (both sexes), contents "Foreign-born", year
  2026; `05185_total.json` the same with the country eliminated (published total of the foreign-born).
- **Coverage**: Norway as a whole only; foreign-born residents only (persons born in Norway are not in the table).
- **Download date**: 2026-11-29
- **Reference date**: 1 January 2026 (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Files** (SHA-256):
  - `05185.meta.json` — cdab94899360e4b7c686fca74c911c9f4f1d71cecb6a063cc1624cde66fa1ebf
  - `05185.json` — 426a88ee1dbce35ea63f754cb3967539fdec2bb43dc516e05dfc5fc47119ecd6
  - `05185_total.json` — 3b4475616270a931453ac60b2ad031297de23cdbfede19669aa414a51087deef
- **Reproduce**: `pipeline/download_ssb_norway_foreign_born.py` + `pipeline/transform_ssb_norway_foreign_born.py`.
