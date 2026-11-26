# Eurostat — demo_r_pjanaggr3: Population on 1 January by broad age group, sex and NUTS 3 region

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_r_pjanaggr3?format=JSON&lang=EN&age=TOTAL&sex=T&unit=NR&sinceTimePeriod=2022
- **Download date**: 2026-11-26 (dataset updated by Eurostat on 2026-11-19)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: population on 1 January; latest year published: 2025 (each region keeps its latest
  published year, from 2022 on).
- **Variable**: total population (age = total, sex = total, unit = number). Shown as the region's total
  population in the tooltip and panel (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the shares of the
  map modes.
- **Classification**: NUTS 2024 codes as published (`boundary_version` `NUTS2024`), levels NUTS 0, 2 and 3;
  codes outside the NUTS 2024 catalogue (aggregates, extra-regio) and NUTS 1 are dropped.
- **File**: `demo_r_pjanaggr3.json` (JSON-stat, 205159 bytes, SHA-256 4e47840d838dc85c4f5752ac72f1b9b4142433da4de7659bc6d7e4ff43a0cc35). Reproduce:
  `pipeline/download_eurostat_population.py` → `data/processed/population/europa_eurostat_demo_r_pjanaggr3.csv`.
