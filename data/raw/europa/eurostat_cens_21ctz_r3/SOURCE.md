# Eurostat — cens_21ctz_r3: Population by country of citizenship, age groups and NUTS 3 region (Census 2021)

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/cens_21ctz_r3?format=JSON&lang=EN&age=TOTAL&sex=T
- **Download date**: 2026-11-17 (dataset published by Eurostat on 2025-05-21)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference year**: 2021 (2021 census round).
- **Variable**: `citizenship_country` (dimension `citizen`: citizenship by country). Filters: age = total, sex = total.
- **Classification**: NUTS 2021 codes, used as published (never recoded) on the GISCO NUTS 2021 1:1M geometry (`boundary_version` `NUTS2021`, see `data/raw/europa/gisco_nuts2021/SOURCE.md`). NUTS 2021 regions without a published value (Mayotte FRY50; Svalbard and Jan Mayen NO0B, total 0) and non-covered countries are marked `no data` (never estimated). Before 2026-11-21 the data were joined to NUTS 2024, which left the regions recoded in 2024 empty.
- **Note**: statistical perturbation; `share` = value / sum of the partition (NAT + countries + residuals RNC/STLS/UNK/*_OTH). See `pipeline/transform_eurostat_cob.py cens_21ctz_r3`.
- **Reproduce**: `pipeline/download_eurostat.py cens_21ctz_r3` + `pipeline/transform_eurostat_cob.py cens_21ctz_r3`.
