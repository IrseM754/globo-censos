# Armstat — permanent population of the Republic of Armenia by marz, as of 1 October 2026

- **Publisher**: Statistical Committee of the Republic of Armenia (Armstat).
- **Source page**: https://armstat.am/en/?nid=82&id=2848 ("Number of Permanent Population of RA as of 1 October in 2026"; publication list https://armstat.am/en/?nid=82).
- **File URL**: https://armstat.am/file/article/population_01_10_26.7z (xlsx inside a 7z archive; the PDF and the "_word" archive hold the same table).
- **Reference date**: 1 October 2026. Permanent population, current statistics on the base of the 2022 population census.
- **Download date**: 2026-11-27
- **Licence**: no open licence. The website states "By using the website, please refer to Statistical Committee RA.
  All rights reserved." The figures are shown citing Armstat; the raw archive is not versioned (CLAUDE.md: sources
  without a clear licence), regenerate it with `pipeline/download_armstat_population.py`.
- **Variable**: total permanent population, published in thousands with one decimal (rounded to 100 persons); written
  as persons (× 1000). Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: Yerevan and the 10 marzes -> AMADM2023 (town rows not used). Checked: the 11 units add up to the
  national figure within the rounding of the published figures.
- **File**: `population_01_10_26.7z` (18261 bytes, SHA-256 45cf9720b5ea5e0d5f8b989387b890135211a3c54c3935e697722a65267a00de).
- **Reproduce**: `pipeline/download_armstat_population.py` → `data/processed/population/armenia_armstat_population.csv`.
