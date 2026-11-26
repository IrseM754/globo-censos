# Eurostat — migr_pop1ctz / migr_pop3ctb: population on 1 January by broad groups of citizenship / country of birth

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<dataset>
- **Query**: {'format': 'JSON', 'lang': 'EN', 'age': 'TOTAL', 'sex': 'T', 'unit': 'NR', 'geo': ['HR', 'EL'], 'lastTimePeriod': 1}
- **Download date**: 2026-11-26 (datasets last updated by Eurostat 2026-11-26T11:00:00+0100)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: 1 January 2025.
- **Countries**: HR, EL — national level only, and only in broad groups: reporting country (NAT), EU27
  countries except the reporting country (EU27_2020_FOR), non-EU27 countries nor reporting country
  (NEU27_2020_FOR), stateless (STLS, citizenship only), unknown (UNK). The overlapping aggregates (EFTA, candidate
  countries, foreign country) are not used (QUESTIONS.md Q68).
- **Files** (SHA-256):
  - `migr_pop1ctz.json` (Population on 1 January by age group, sex and citizenship) — c4ac6f2d10db72f32c1a0e6c9a5b7a7587d19cd1079e02cb299f24f3e4fefc80
  - `migr_pop3ctb.json` (Population on 1 January by age group, sex and country of birth) — de0db36e3af84a9d3c08755ebfe3a16a54572b398d3505d19371d26361098344
- **Reproduce**: `pipeline/download_eurostat_migr_pop_groups.py` + `pipeline/transform_eurostat_migr_pop_groups.py`.
