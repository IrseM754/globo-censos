# CYSTAT — end-of-year de jure population by district, 31 December 2024

- **Publisher**: Statistical Service of Cyprus (CYSTAT).
- **API**: CYSTAT-DB PxWeb, https://cystatdb.cystat.gov.cy/api/v1/en/8.CYSTAT-DB/Population/Population/1820055E.px (table 1820055E "End of the Year De Jure Population by District (Urban/Rural
  Areas), Annual", English edition, no key).
- **Reference date**: end of 2024 (31 December). Table last updated 2025-12-19T12:31:51.
- **Download date**: 2026-11-28
- **Licence**: not stated by CYSTAT-DB (QUESTIONS.md Q36): the raw extract is not versioned, regenerate it with
  `pipeline/download_cystat_population.py`. Source cited as: Statistical Service of Cyprus (CYSTAT), demographic
  statistics.
- **Query**: urban/rural = Total, every district and the Total, year = 2024, measure = "Number (000's)".
  JSON-stat 2.
- **Variable**: total de jure population, published in thousands with one decimal; written as published x 1000
  (rounded to the hundred). Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the 5 districts of the government-controlled area -> CYDIST2021 (by name; the census 2021
  units). "Areas without 2021 census figures" gets no population. Districts add up to the published Total
  (983 thousand) within 0.3 thousand (rounding, as CYSTAT notes; checked). CYSTAT notes: N.A.: Not applicable. 1. The figures may not add up to the total due to rounding. 2. Demographic statistics have been revised for the period 2012-2022, based on the final results of the Census of Population and Housing 2021.
- **File**: `1820055E_2024.json` (2087 bytes, SHA-256 02cf14b9e769918aae7518b11c0179f940eafc20e7a9735433c47d1eb8162835).
- **Reproduce**: `pipeline/download_cystat_population.py` → `data/processed/population/cyprus_cystat_population.csv`.
