# SSB (Statistics Norway) — total population, 1 January 2026

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank.
- **Table**: 07459 — Population, by sex and one-year age groups (M) (https://www.ssb.no/en/statbank/table/07459/)
- **API**: PxWeb v0, https://data.ssb.no/api/v0/en/table/07459 (POST query, json-stat2), English edition.
- **Selection**: every region (the whole country, counties, municipalities, including historical codes), sex and
  age eliminated (= totals, both variables allow elimination), contents "Persons", year 2026 (newest year on the
  download date).
- **Download date**: 2026-11-27
- **Reference date**: 1 January 2026 (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Files** (SHA-256, versioned; regenerate with `pipeline/download_ssb_population.py`):
  - `07459.meta.json` — b3f703c187bc43a1b6586590dee3c7acceee33d93eccf6d05620f7bd1dc1824a
  - `07459.json` — 70749fbbe49fc23472fa5cba85cf8ce2f7c2fb16ea71cf5df9193ed3d6cadbd7
- **Used for** (`pipeline/population_ssb_norway.py`): total population of Norway (NUTS 0), its counties (NUTS 3)
  and municipalities (LAU 2024), shown in the tooltip and panel (Phase 0c F2), never mixed with the map shares.
