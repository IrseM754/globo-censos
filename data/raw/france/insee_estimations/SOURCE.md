# INSEE — local population estimates, 1 January 2026 (France, departments)

- **Publisher**: Institut national de la statistique et des études économiques (INSEE), Melodi API (no key).
- **Dataset**: `DS_ESTIMATION_POPULATION` — "Estimations localisées de population - séries longues" (https://api.insee.fr/melodi/file/DS_ESTIMATION_POPULATION/DS_ESTIMATION_POPULATION_CSV_FR, modified 2026-08-05T16:36:59.951695882):
  measure POP_JAN_1ST, all ages, both sexes; France, regions, departments. Newest year **2026** (provisional).
- **Download date**: 2026-11-27
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab); source: Insee, Estimations de population.
- **Reference date**: 1 January 2026.
- **Files** (versioned):
  - `DS_ESTIMATION_POPULATION.zip` — https://api.insee.fr/melodi/file/DS_ESTIMATION_POPULATION/DS_ESTIMATION_POPULATION_CSV_FR (3482306 bytes, SHA-256 3dede39ce3971f5c83fd67efe1113972520c841d9570a02ba87fa814ec6c2cf2)
- **Use** (`pipeline/download_insee_population.py`): total population of France, its NUTS 2 and NUTS 3 regions,
  shown as the region's population (Phase 0c F2), never mixed with the map shares.
