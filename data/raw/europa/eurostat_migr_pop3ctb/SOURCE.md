# Eurostat — migr_pop3ctb: Population on 1 January by age group, sex and country of birth

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/migr_pop3ctb
- **Query**: {'format': 'JSON', 'lang': 'EN', 'age': 'TOTAL', 'sex': 'T', 'unit': 'NR', 'geo': ['HU', 'RO', 'BG', 'SI', 'LU', 'BE', 'IT', 'NO', 'CZ', 'LV'], 'lastTimePeriod': 1}
- **Download date**: 2026-11-26 (dataset last updated by Eurostat 2026-11-26T11:00:00+0100)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: 1 January 2025 (newest year published for the requested countries).
- **Countries**: HU, RO, BG, SI, LU, BE, IT, NO, CZ, LV — national level only (Eurostat publishes these tables by country, not by region).
- **Variable**: `country_of_birth` (dimension `c_birth`), whole population, every country as published, nationals as
  `NAT` («Reporting country»). Filters: age = total, sex = total, unit = number.
- **Files** (SHA-256):
  - `migr_pop3ctb.json` — 7117ba0b382c2033241839dbe016bd4a99238ef8005b6c7e32a86f2e688bd13a
- **Reproduce**: `pipeline/download_eurostat_migr_pop.py` + `pipeline/transform_eurostat_migr_pop.py migr_pop3ctb`.
