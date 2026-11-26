# Eurostat — migr_pop1ctz: Population on 1 January by age group, sex and citizenship

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/migr_pop1ctz
- **Query**: {'format': 'JSON', 'lang': 'EN', 'age': 'TOTAL', 'sex': 'T', 'unit': 'NR', 'geo': ['HU', 'RO', 'BG', 'SI', 'LU', 'BE', 'IT', 'NO', 'CZ', 'LV'], 'lastTimePeriod': 1}
- **Download date**: 2026-11-26 (dataset last updated by Eurostat 2026-11-26T11:00:00+0100)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: 1 January 2025 (newest year published for the requested countries).
- **Countries**: HU, RO, BG, SI, LU, BE, IT, NO, CZ, LV — national level only (Eurostat publishes these tables by country, not by region).
- **Variable**: `citizenship_country` (dimension `citizen`), whole population, every country as published, nationals as
  `NAT` («Reporting country»). Filters: age = total, sex = total, unit = number.
- **Files** (SHA-256):
  - `migr_pop1ctz.json` — 93442a293db2da99a8790995f45b6f3abbe90f588c8ebb65d0287d6ada6248e6
- **Reproduce**: `pipeline/download_eurostat_migr_pop.py` + `pipeline/transform_eurostat_migr_pop.py migr_pop1ctz`.
