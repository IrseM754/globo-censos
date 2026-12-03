# Statbel (Belgium) — Population par origine et pays de naissance, par commune (timeline, 1 January 2000)

- **Publisher**: Statbel (Direction générale Statistique – Statistics Belgium), statistic «Diversité selon
  l'origine» (from the National Register).
- **Page**: https://statbel.fgov.be/fr/themes/population/structure-de-la-population/origine
- **File**: `Origine_par_commune.xlsx` — https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.13%20Herkomst/Origine%20par%20commune.xlsx (2861953 bytes, SHA-256 daaea18493f021c57cbcaf3ae93facff54680169a1114984abede241427a42c4)
- **Download date**: 2026-12-03
- **Licence**: Statbel publishes its statistics for free reuse with the source cited («Source: Statbel»); the exact
  licence text was not checked at download time, so the raw file is **not versioned** until it is confirmed
  (regenerate with `pipeline/download_statbel_origin2000_timeline.py`).
- **Content**: one sheet per 1 January from 2000 on: Belgium, regions, provinces, arrondissements and communes of
  that year, by origin group («Belge d'origine belge», «Belge ayant une origine étrangère» with its sub-groups,
  «Non-belge») and «Né en Belgique» / «Né hors Belgique».
- **Reference date used**: 1 January 2000 (sheet `2000`: the 589 communes of that date).
- **Use**: first step of the timeline (QUESTIONS.md Q125).
- **Reproduce**: `pipeline/download_statbel_origin2000_timeline.py`, then
  `pipeline/transform_statbel_origin2000_timeline.py`.
