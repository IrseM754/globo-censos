# U.S. Census Bureau — Population Estimates Program (PEP), Vintage 2025

- **URL**: https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/ (files below)
- **Download date**: 2026-11-26
- **Licence**: public domain (U.S. Government Work).
- **Reference date**: resident population on 1 July 2025 (Vintage 2025, released March 2026 for states and
  counties). The next vintage (2026) is expected in March 2027.
- **Variable**: total resident population. Shown as the region's total population in the tooltip and panel
  (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the United States (SUMLEV 010, 50 states and DC; region_id `US`, level `nation`), states, DC and Puerto Rico (state FIPS) and counties / county equivalents (5-digit FIPS,
  Connecticut planning regions), joined to the Cartographic Boundary 2024 catalogues (`CB2024`).
- **Files** (bytes, SHA-256):
  - `NST-EST2025-ALLDATA.csv` (state/totals/NST-EST2025-ALLDATA.csv): 53555 bytes, 92188e29cb0a67dcf95afa7d6c47359409782f086478b70ea4128eb70e223ca9
  - `co-est2025-alldata.csv` (counties/totals/co-est2025-alldata.csv): 2071735 bytes, 4f5a499d851e2cb48fd7a5405e5a9235453a8a66933657aacd10df0e264f35d5
  - `cc-est2025-agesex-72.csv` (puerto-rico/asrh/cc-est2025-agesex-72.csv): 249822 bytes, 016d638e0a1d22240e3f0aae471e938706956ccdbf5a5bc62ad0206085f499bb
- **Reproduce**: `pipeline/download_census_pep_population.py` → `data/processed/population/eeuu_census_pep2025.csv`.
