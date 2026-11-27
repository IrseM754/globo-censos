# National Bureau of Statistics of the Republic of Moldova — usually resident population by districts, 1 January 2026

- **Publisher**: Biroul Naţional de Statistică (BNS), statbank.statistica.md.
- **API**: BNS PxWeb, https://statbank.statistica.md/PxWeb/api/v1/en/20%20Populatia%20si%20procesele%20demografice/POP010/POPro/POP010400rclreg.px (English edition). Table page: https://statbank.statistica.md/PxWeb/pxweb/en/20%20Populatia%20si%20procesele%20demografice/20%20Populatia%20si%20procesele%20demografice__POP010__POPro/POP010400rclreg.px/
- **Reference date**: 1 January 2026. Usually resident population (estimate based on the census and on
  vital and migration statistics), without the Left Bank of the Dniester and Bender municipality.
- **Download date**: 2026-11-27
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova".
- **Query**: districts = all, age groups = total, areas = whole country, sex = total, year = 2026. JSON-stat 2.
- **Variable**: total population. Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: raions, Chisinau, Balti and Gagauzia -> MDRAI2020; "Whole country" -> MDADM2024 `MD`. The
  development regions (Nord, Centru, Sud) are left out. No figure for the Left Bank (MD-SN) nor Bender (MD-BD).
- **File**: `POP010400rclreg_2026.json` (2220 bytes, SHA-256 68e3977c561a283095fc6e681cc39a618bad17f6e6736d4e53212cc4461a3c1e).
- **Reproduce**: `pipeline/download_bns_moldova_population.py` → `data/processed/population/moldova_bns_population.csv`.
