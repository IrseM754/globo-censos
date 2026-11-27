# Ufficio Nazionale di Statistica (San Marino) — resident population, September 2026

- **Publisher**: Ufficio Nazionale di Statistica della Repubblica di San Marino (Ufficio Informatica, Tecnologia,
  Dati e Statistica).
- **Page**: https://www.statistica.sm/pub1/StatisticaSM/Dati-statistici/Popolazione/Struttura-Demografica.html ("Dati statistici -> Popolazione -> Struttura demografica").
- **File**: `popolazione_presente_per_cittadinanza.xlsx` — https://www.statistica.sm/pub1/StatisticaSM/dam/jcr:b2d2abbf-304e-47f0-a0c8-6e4d083471d3/popolazione_presente_per_cittadinanza.xlsx (9661 bytes, SHA-256 e709653f5b749103c8b1747079b059aa0081ff72de7fc875444bc02b900a1c1a)
- **Reference date**: September 2026 (latest monthly column of the workbook "Popolazione presente per
  cittadinanza"; register population of the month).
- **Download date**: 2026-11-27
- **Licence**: as printed in the workbook: "I dati elaborati sono patrimonio della collettività: è consentito il
  loro utilizzo e la loro pubblicazione con la citazione della fonte" (use and publication allowed, citing the
  source). File versioned. Cited as "Ufficio Nazionale di Statistica della Repubblica di San Marino".
- **Variable**: "Popolazione con Residenza anagrafica", Totale (all citizenships, both sexes) = 34151 persons;
  stay-permit holders ("Popolazione Soggiornante") are not residents and are not counted. Checked: equals the sum of
  the Sammarinesi, Italiani and Altri totals. Shown as the total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the whole country as one unit (SMADM2017 `SM`, QUESTIONS.md Q40 = A).
- **Reproduce**: `pipeline/download_statistica_sanmarino_population.py` →
  `data/processed/population/san_marino_statistica_population.csv`.
