# Ufficio Nazionale di Statistica (San Marino) — population by citizenship

- **Publisher**: Ufficio Nazionale di Statistica della Repubblica di San Marino (Ufficio Informatica, Tecnologia,
  Dati e Statistica).
- **Page**: https://www.statistica.sm/pub1/StatisticaSM/Dati-statistici/Popolazione/Struttura-Demografica.html ("Dati statistici -> Popolazione -> Struttura demografica").
- **File**: `popolazione_presente_per_cittadinanza.xlsx` — https://www.statistica.sm/pub1/StatisticaSM/dam/jcr:b2d2abbf-304e-47f0-a0c8-6e4d083471d3/popolazione_presente_per_cittadinanza.xlsx (9661 bytes, SHA-256 e709653f5b749103c8b1747079b059aa0081ff72de7fc875444bc02b900a1c1a)
- **Content**: "Popolazione presente per cittadinanza": population with residence in the civil register
  ("Popolazione con Residenza anagrafica") by citizenship (Sammarinesi, Italiani, Altri) and sex, and holders of a
  stay permit ("Popolazione Soggiornante"); yearly columns (2016-) and the months of the last two years. Whole
  country only (no breakdown by castello).
- **Reference date used**: the latest monthly column, September 2026 (newest official figure, QUESTIONS.md Q58),
  i.e. the register at the end of that month (applied 2026-11-27; before, the yearly December 2025 column).
- **Download date**: 2026-11-24
- **Licence**: as printed in the workbook: "I dati elaborati sono patrimonio della collettività: è consentito il
  loro utilizzo e la loro pubblicazione con la citazione della fonte" (use and publication allowed, citing the
  source). File versioned. Cited as "Ufficio Nazionale di Statistica della Repubblica di San Marino".
- **Variable used** (transform: `pipeline/transform_statistica_sanmarino.py`): citizenship of the resident
  population -> `citizenship_country`; San Marino drawn as one unit (QUESTIONS.md Q40 = A), boundary version SMADM2017.
