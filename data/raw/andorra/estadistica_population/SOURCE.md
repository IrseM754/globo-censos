# Departament d'Estadística (Andorra) — total population by parish, 2025

- **Publisher**: Departament d'Estadística, Govern d'Andorra (data source stated in the table: "Comuns i entitats
  vinculades", the parish councils).
- **API**: public statistics API, https://sig.govern.ad/Sigdde.Public/estadistiquesdades/api/data (documentation:
  https://www.estadistica.ad/portal/apps/sites/#/estadistica-ca/pages/api-data-query); GET, no key, JSON-stat 2.
- **Table**: division 798 "Població per parròquia" / "Total population by parish", yearly; newest year **2025**
  (table last updated 2026-06-26).
- **Reference date**: year 2025 (yearly figure; the table does not state the day).
- **Download date**: 2026-11-27
- **Licence**: no licence statement found (as for the other Andorra tables, QUESTIONS.md Q39): raw extracts **not
  versioned**, regenerate them with `pipeline/download_estadistica_andorra_population.py`. Source cited as:
  Departament d'Estadística del Govern d'Andorra.
- **Variable**: total population. Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the seven parishes -> ADPAR2007. Checked: the parishes add up exactly to the published total
  (89058).
- **Files**:
  - `division_798.ca.json` — https://sig.govern.ad/Sigdde.Public/estadistiquesdades/api/data?file=json-stat&idDivision=798&startDate=2000&endDate=2026&language=ca (6261 bytes, SHA-256 02bf1bcd30867e9fa939df47f94526519312425671115c69ddd46625ea8e6ee2)
  - `division_798.en.json` — https://sig.govern.ad/Sigdde.Public/estadistiquesdades/api/data?file=json-stat&idDivision=798&startDate=2000&endDate=2026&language=en (6270 bytes, SHA-256 7e70b93608636d4f9951fab69bff73bcfc6b212f8c30dd12a765e635aee4ba8f)
- **Reproduce**: `pipeline/download_estadistica_andorra_population.py` →
  `data/processed/population/andorra_estadistica_population.csv`.
