# ČSÚ — Demographic Handbook 2012 (Demografická příručka 2012), table 1-17 (timeline)

- **Publisher**: Czech Statistical Office (Český statistický úřad, ČSÚ).
- **Page**: https://csu.gov.cz/produkty/demograficka-prirucka-2012-xwafiyp4ne (saved as `page.html`).
- **Table**: 1-17 "Obyvatelstvo podle národnosti a mateřského jazyka podle výsledků sčítání lidu v letech 1970,
  1991, 2001 a 2011" / "Population by ethnicity and mother language by 1970, 1991, 2001 and 2011 censuses"
  (bilingual; one block per census, rows = mother tongue, columns = ethnicity, first column "celkem / Total").
- **Download date**: 2026-12-04
- **Licence**: https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu (ČSÚ terms
  of use: free re-use with the source cited). Source to cite: Czech Statistical Office (ČSÚ), Demographic
  Handbook 2012 (census results of 2001 and 2011).
- **Reference dates**: censuses of 1 March 2001 (permanently resident population, including foreigners with
  long-term residence) and 26 March 2011 (usually resident population). "." = not published separately in that
  census (included in "Ostatní / Other"); in 2011 "Ostatní" includes persons with two mother tongues (footnote 3).
- **Use**: mother tongue of the Czech Republic in 2001 for the timeline (QUESTIONS.md Q84). The blocks of 1970
  and 1991 are not used (1991 comes from the census tables themselves, `cesko/czso_census1991_timeline`); the
  block of 2011 is only a cross-check: the 2011 mother tongue comes by kraj from Tab. 614 of the census volumes
  (`cesko/czso_census2011_timeline`).
  Transform: `pipeline/transform_czso_handbook2012_timeline.py`.
- **Files** (size, SHA-256, URL):
  - `page.html` (209134 bytes) — 1c2ddda7f00fa14c6d27b00e459413a5c10348ac49a1466745ba398d634fca43 — https://csu.gov.cz/produkty/demograficka-prirucka-2012-xwafiyp4ne
  - `4032130117.xls` (53248 bytes) — e9b96cd246c4aa83fd70b095cecbf4fae2d9869931e06396750e7eb1017c158d — https://csu.gov.cz/docs/107508/e60906f6-0c6e-aa36-dc90-dceca3bdde4d/4032130117.xls?version=1.0
