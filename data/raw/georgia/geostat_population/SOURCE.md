# Geostat — population as of 1 January 2026 by regions and self-governed units

- **Publisher**: National Statistics Office of Georgia (Geostat).
- **Source page**: https://www.geostat.ge/en/modules/categories/41/population ("Population" category, data file "Population as of 1 January by regions and self-governed units").
- **File URL**: https://www.geostat.ge/media/83943/01-population-by-self-governed-unit.xlsx
- **Reference date**: 1 January 2026. Estimate based on the 2024 General Population Census plus natural and
  migration movement; no figures for the occupied territories (Abkhazia, Tskhinvali region / South Ossetia).
- **Download date**: 2026-11-27
- **Licence**: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for
  any purpose, citing "Source: National Statistics Office of Georgia (Geostat)".
- **Variable**: total population, published in thousands with three decimals (= whole persons). Shown as the
  region's total population in the tooltip and panel (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the shares
  of the map modes.
- **Geography**: Tbilisi, Adjara and the nine regions -> GEADM2019; self-governed units -> GEMUN2019. Checked: the
  units add up to their region and the regions to Georgia.
- **File**: `01-population-by-self-governed-unit.xlsx` (34538 bytes, SHA-256 6987eede051a0a3b28ec7dc69890c2b1eb0a6759018c8152262c335b38947e26).
- **Reproduce**: `pipeline/download_geostat_georgia_population.py` → `data/processed/population/georgia_geostat_population.csv`.
