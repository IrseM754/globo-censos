# ČSÚ — Population and Housing Census 2001 (SLDB 2001): basic information on districts and regions (timeline)

- **Page**: https://csu.gov.cz/datove-publikace-ze-scitani-2001 ("Datové publikace ze sčítání 2001"; saved as `page.html`), publication "Základní informace o
  okresech a krajích" (code e-4107-03, ČSÚ, 12 May 2003, definitive results).
- **English labels**: https://csu.gov.cz/msk/vysledky-sldb-2001-podle-kraju ("Výsledky SLDB 2001 podle krajů", ČSÚ regional office Ostrava; saved as
  `page_labels.html`): bilingual tables A.2 (citizenship), A.6 (religion) and D.1 (selected data by kraj), used only
  for the official English names of the categories.
- **URLs**:
  - https://csu.gov.cz/datove-publikace-ze-scitani-2001
  - https://csu.gov.cz/msk/vysledky-sldb-2001-podle-kraju
  - https://csu.gov.cz/docs/107516/d12657ed-36b7-01c2-0e07-87cc31ca1544/e-4107-03.pdf
  - https://csu.gov.cz/docs/107815/966b731c-a7e7-c761-de1a-472903fa3ae9/810pa02.xls
  - https://csu.gov.cz/docs/107815/7e149ece-6558-5b7c-7e1c-80185118ad07/810pa06.xls
  - https://csu.gov.cz/docs/107815/d387f991-a110-5377-015f-31b8ba545034/810pd01.xls
- **Download date**: 2026-12-02
- **Licence**: https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu (ČSÚ terms of use: free re-use with the source cited). Source to cite: Czech Statistical
  Office (ČSÚ), Population and Housing Census 2001.
- **Reference date**: census moment, midnight 28 February / 1 March 2001; usually resident population (persons with
  permanent or long-term residence); territorial and administrative structure of 1 March 2001.
- **Text**: `e-4107-03.txt` = `pdftotext -table -enc UTF-8 e-4107-03.pdf` (pdftotext version 4.00).
- **Layout**: `e-4107-03.pdf`, one double page per territory (Czech Republic, 14 kraje, 77 okresy); the left page is
  table 111 (columns: males, females, total, % of total). Used: rows "Osoby se státním občanstvím" (Czech Republic,
  Slovak Republic, EU states, other), "Obyvatelstvo podle národnosti" (12 rows) and "Obyv. podle náboženského vyznání"
  (believers, of whom 8 churches and "ostatní a nepřesně určené"; no religion; not stated).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_czso_czechia_census2001_timeline.py`.
- **Files** (SHA-256):
  - `page.html` (72514 bytes) — 5ede9e2bff297f16ab280bfc21cc09238c81e57d5368aaea96826f3e4c1f20a6
  - `page_labels.html` (70173 bytes) — cc49e305be8ec9ef30f89d214ca55cf9b5211d07ada768a583f8c09cd9077395
  - `e-4107-03.pdf` (12657055 bytes) — 7a268cedf46984741e399b3e5613bfb92b867c758b47f5c75abbe81eeb6440f9
  - `e-4107-03.txt` (4596960 bytes) — 012a9f3fac3408c131fec81572eca4a69ed945fc4614f4f86260555024217933
  - `810pa02.xls` (34816 bytes) — d4bfc0a5c33f6911b63daebc7c874257a8d53ef89e9fe703e539b4891dbc996e
  - `810pa06.xls` (34816 bytes) — 0b8962f36522923ad23572a253e424735583e0d53211346a2ccfab7b1e99b66d
  - `810pd01.xls` (128000 bytes) — 0aeb39078f3f35710d088fdaf1bdd0d47fa058dc037e69f44d75ed583605c872
