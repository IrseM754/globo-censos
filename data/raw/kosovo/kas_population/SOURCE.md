# KAS — estimated population of Kosovo by municipality, 31 December 2025

- **Publisher**: Kosovo Agency of Statistics (KAS / ASK).
- **API**: ASKdata PxWeb, https://askdata.rks-gov.net/api/v1/en/ASKdata/Population/Estimate,%20projection%20and%20structure%20of%20population/Population%20estimate/tab03.px (table tab03 "Total Estimated Kosovo Population", English edition, no key).
- **Reference date**: 31 December 2025 (variable "Kosovo's total population estimated (31 December of the chosen
  year)"). Table last updated 2026-08-31T13:35:34.
- **Download date**: 2026-11-28
- **Licence**: not stated by KAS (as for the census tables): the raw extract is not versioned, regenerate it with
  `pipeline/download_kas_population.py`. Source cited as: Kosovo Agency of Statistics (KAS), population estimates.
- **Query**: every municipality and KOSOVA, year = 2025, variable = population on 31 December. JSON-stat 2.
- **Variable**: total population. Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: 38 municipalities -> XKMUN2017; KOSOVA -> NUTS 2024 XK and XK00. The municipalities add up to the
  KOSOVA row within 10 persons (independent rounding; checked). KAS publishes no figure for the 7 NUTS 2024
  regions (XK001-XK007): their population is the sum of their municipalities' published figures, with the
  assignment of `data/boundaries/XKMUN2017.nuts2024.csv` (the one used to sum the census 2024 tables).
- **File**: `tab03_2025.json` (1821 bytes, SHA-256 a4b5240e62a55183fd71ae3a7c0b2ce5f48516748085ef985e0c832021322fb4).
- **Reproduce**: `pipeline/download_kas_population.py` → `data/processed/population/kosovo_kas_population.csv`.
