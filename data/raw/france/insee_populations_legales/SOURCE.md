# INSEE — legal populations (population municipale) by commune, census RP 2023

- **Publisher**: Institut national de la statistique et des études économiques (INSEE), Melodi API (no key).
- **Dataset**: `DS_POPULATIONS_REFERENCE` — "Populations de référence" (https://api.insee.fr/melodi/file/DS_POPULATIONS_REFERENCE/DS_POPULATIONS_REFERENCE_2023_CSV_FR, modified 2025-12-18T12:00:16.299984912): measure PMUN (population
  municipale) of every commune, census RP **2023** (reference date 1 January 2023, geography of
  1 January 2025).
- **COG 2025 commune movements**: `v_mvt_commune_2025.csv` (https://www.insee.fr/fr/statistiques/fichier/8377162/v_mvt_commune_2025.csv, page https://www.insee.fr/fr/information/8377162): communes changed after 2024-01-01
  (other than renamed) get no legal population on the LAU 2024 polygons.
- **Download date**: 2026-11-27
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab); source: Insee, Recensement de la population
  2023, populations légales; Insee, Code officiel géographique 2025.
- **Reference date**: 1 January 2023.
- **Files** (versioned):
  - `DS_POPULATIONS_REFERENCE_2023.zip` — https://api.insee.fr/melodi/file/DS_POPULATIONS_REFERENCE/DS_POPULATIONS_REFERENCE_2023_CSV_FR (985016 bytes, SHA-256 f862ddd2a9135f80034fb3408ec8939626da044710406cabef887c2393a3984f)
  - `v_mvt_commune_2025.csv` — https://www.insee.fr/fr/statistiques/fichier/8377162/v_mvt_commune_2025.csv (2053190 bytes, SHA-256 731fca6b9d330b70d654c3c019f43048df376a90dcb93414641526adc21d8c84)
- **Use** (`pipeline/download_insee_population.py`): total population of the communes (LAU 2024), shown as the
  region's population (Phase 0c F2), never mixed with the map shares.
