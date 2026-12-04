# Armstat — 2001 Population Census of the Republic of Armenia, national tables 5.2, 6.2, 6.3 (timeline)

- **Publisher**: Statistical Committee of the Republic of Armenia (Armstat; in 2003, National Statistical Service).
- **Page**: https://armstat.am/en/?nid=748 ("The Results of 2001 Population Census of RA", saved as `page.html`);
  one PDF per table, trilingual (Armenian, English, Russian).
- **Tables**: 5.2 "De Jure Population (Urban, Rural) by Ethnicity and Languages" (ethnicity by mother tongue);
  6.2 "The Division of De Jure Population by Country of Citizenship, Duration of Residing in Permanent Place of
  Residence, Sex and Age"; 6.3 "De Jure Population by the Place of Birth (marzes of RA and foreign countries), Sex
  and Age". De jure (permanent) population, Republic of Armenia as a whole.
- **Reference date**: 10 October 2001 (census moment).
- **Download date**: 2026-12-04
- **Licence**: no open licence ("By using the website, please refer to Statistical Committee RA. All rights
  reserved."): shown citing Armstat; **PDFs and their texts not versioned**; regenerate with
  `pipeline/download_armstat_armenia_census2001_timeline.py`. Permission to be asked in Phase 7.
- **Text**: `<table>.txt` = `pdftotext -raw -enc UTF-8` of each PDF. The Armenian and Russian labels use legacy
  fonts and come out as Latin-1 letters; the English labels and the figures are plain text.
- **Use**: ethnicity, mother tongue, citizenship and place of birth of Armenia in 2001 for the timeline
  (QUESTIONS.md Q84); whole country only. Transform: `pipeline/transform_armstat_armenia_census2001_timeline.py`.
- **Files** (size, SHA-256, URL; not versioned except `page.html`):
  - `page.html` (199258 bytes) — ac115d7394ff1b439a427ca4e3b05685c68bf9dee26c9c03c2e9f2fc1e60f9a9 — https://armstat.am/en/?nid=748
  - `5.2.pdf` (80951 bytes) — ea3599d32220d7e4c7e24be36c4fb0cc6a42a6c1e19f9764fe9d9a1f363cdd1f — https://armstat.am/census2001/pdfs/52.pdf
  - `6.2.pdf` (83623 bytes) — 63e13bd43a0e5552ba45c845a6a96b31744542b33f445242c7cc2f33453f8011 — https://armstat.am/census2001/pdfs/62.pdf
  - `6.3.pdf` (118435 bytes) — c01bf0a6000a2418e37b5d4318f29a220a3c93e407a3b6d81d7e534fc6e07379 — https://armstat.am/census2001/pdfs/63.pdf
