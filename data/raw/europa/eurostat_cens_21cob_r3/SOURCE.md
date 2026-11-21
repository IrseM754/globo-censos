# Eurostat — cens_21cob_r3: Population by country of birth, age groups and NUTS 3 region (Census 2021)

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/cens_21cob_r3?format=JSON&lang=EN&age=TOTAL&sex=T
- **Download date**: 2026-11-17 (dataset updated by Eurostat on 2025-05-21)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference year**: 2021 (2021 census round).
- **Variable**: `country_of_birth` (c_birth). Filters: age = total, sex = total.
- **Coverage**: EU countries + IS, LI, NO, CH depending on availability; does NOT include the United Kingdom or non-EU Balkan countries.
- **Classification**: NUTS 2021 codes, used as published (never recoded) on the GISCO NUTS 2021 1:1M geometry (`boundary_version` `NUTS2021`, see `data/raw/europa/gisco_nuts2021/SOURCE.md`). NUTS 2021 regions without a published value (Mayotte FRY50; Svalbard and Jan Mayen NO0B, total 0) and non-covered countries are marked `no data` (never estimated). Before 2026-11-21 the data were joined to NUTS 2024, which left the regions recoded in 2024 empty.
- **Note**: figures carry statistical perturbation and do not sum exactly to TOTAL; `share` = value / sum of the categories of the partition used (see `pipeline/transform_eurostat_cob.py`).
- **File**: `cens_21cob_r3.json` (JSON-stat) (5 MB, versioned). Reproduce: `pipeline/download_eurostat.py` + `pipeline/transform_eurostat_cob.py`.
