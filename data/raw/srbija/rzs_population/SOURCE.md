# SORS — Estimates of population by age and sex (beginning, middle and end of year), table 18010403

- **Database page**: https://data.stat.gov.rs/Home/Result/18010403?languageCode=en-US (Statistical Office of the Republic of Serbia, data.stat.gov.rs; table last updated
  7/1/2026). Data requested with the page's own POST to `https://data.stat.gov.rs/Home/DisplayResult` (indicators 18010403IND01, 18010403IND03, period 2025,
  sex Total, age Total, all NSTJ territories listed on the page).
- **Download date**: 2026-11-28
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): data "may be downloaded, reproduced,
  distributed, shared, and used for commercial and non-commercial purposes (unless otherwise indicated), provided
  that any changes to the data are clearly indicated" and SORS is cited.
- **Reference date**: population estimates on 1 January 2025 and on 31 December 2025. The page notes: "since
  1999 without data for AP Kosovo and Metohija".
- **Content**: one JSON record per indicator × territory (NSTJ code: RS, RS1/RS2, RS11–RS22, RS110–RS229), with
  the value (`Vrednost`) and its status flag (`IDStatusPodatka`). Used only for the total population (F2 field).
- **File**: `18010403_2025.json` (18243 bytes, SHA-256 f6f5ee100ea43b5496b6388aa1a798ba3285f9e4a17c90339a673a417e963650). Reproduce: `pipeline/download_rzs_population.py`; then
  `pipeline/population_rzs_serbia.py`.
