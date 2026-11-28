# Eurostat — demo_gind: Population change, demographic balance at national level (indicator JAN)

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_gind?format=JSON&lang=EN&indic_de=JAN&sinceTimePeriod=2024
- **Download date**: 2026-11-28 (dataset updated by Eurostat on 2026-11-26)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Variable**: JAN = population on 1 January (national level), total. Shown as the total population of the
  country in the tooltip and panel (Phase 0c F2, QUESTIONS.md Q58.3) only where it is newer than the regional
  dataset demo_r_pjanaggr3 and no national population file gives that region.
- **Latest year**: 2026. Status flags of the figures written: BA p, BE p, CY p, EL ep, MT none, RS none.
- **File**: `demo_gind_jan.json` (JSON-stat, 6642 bytes, SHA-256 1f452ecef7488a89da3b11f247ae5ad56269e20e977a03b0294fbb4c900d1dd1). Reproduce:
  `pipeline/population_eurostat_national.py` → `data/processed/population/eurostat_demo_gind_national.csv`.
