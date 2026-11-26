# Eurostat — migr_pop3ctb: Population on 1 January by age group, sex and country of birth

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/migr_pop3ctb
- **Query**: {'format': 'JSON', 'lang': 'EN', 'age': 'TOTAL', 'sex': 'T', 'unit': 'NR', 'geo': ['HU', 'RO', 'BG', 'SI'], 'lastTimePeriod': 1}
- **Download date**: 2026-11-26 (dataset last updated by Eurostat 2026-11-19T23:00:00+0100)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: 1 January 2025 (newest year published for the requested countries).
- **Countries**: HU, RO, BG, SI — national level only (Eurostat publishes these tables by country, not by region).
- **Variable**: `country_of_birth` (dimension `c_birth`), whole population, every country as published, nationals as
  `NAT` («Reporting country»). Filters: age = total, sex = total, unit = number.
- **Files** (SHA-256):
  - `migr_pop3ctb.json` — aa940f0e3be81df624ac7d2949465c35f920e07d3d0d2eff0e1557b7ba811752
- **Reproduce**: `pipeline/download_eurostat_migr_pop.py` + `pipeline/transform_eurostat_migr_pop.py migr_pop3ctb`.
