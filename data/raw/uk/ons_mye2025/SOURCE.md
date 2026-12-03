# Office for National Statistics — Population estimates for the UK, England, Wales, Scotland and Northern Ireland: mid-2025

- **URL**: https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland/mid2025/mye25tablesuk.xlsx (dataset page: https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland)
- **Download date**: 2026-11-26
- **Licence**: Open Government Licence v3.0.
- **Reference date**: resident population at 30 June 2025 (mid-2025 estimates, published 1 October 2026; England
  and Wales by ONS, Scotland by NRS — rounded to the nearest 10 —, Northern Ireland by NISRA). Next release:
  summer 2027.
- **Variable**: total resident population, all ages (sheet "MYE2 - Persons", column "All ages"). Shown as the
  region's total population in the tooltip and panel (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the
  shares of the map modes.
- **Geography**: local authorities (`UKLAD2023`), ITL1 = English regions, Wales, Scotland, Northern Ireland
  (`UKITL2021`) and the four countries (`UKCTRY2023` nation), codes as published.
- **File**: `mye25tablesuk.xlsx` (1026940 bytes, SHA-256 8ae244e3341257ecccaee55f4973fe12f46afe6656ead6c1a9ed3f4f8585e40f).
- **Reproduce**: `pipeline/download_ons_mye_population.py` → `data/processed/population/uk_ons_mye2025.csv`.
