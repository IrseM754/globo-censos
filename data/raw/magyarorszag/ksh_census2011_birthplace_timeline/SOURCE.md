# KSH — Population Census 2011, demographic data: population by place and country of birth, 2001 and 2011 (timeline)

- **Publisher**: Központi Statisztikai Hivatal (KSH, Hungarian Central Statistical Office).
- **Page**: https://www.ksh.hu/nepszamlalas/tablak_demografia ("2011. évi népszámlálás — Demográfiai adatok";
  saved as `page.html`, ISO-8859-2).
- **Tables**:
  - 1.1.9 "A népesség száma és megoszlása születési hely és nemek szerint" (population by place of birth and
    sex; blocks 1930, 1949, 2001, 2011: born in Hungary, born abroad, born at an unknown place, total). The block
    2001 is used (column "Összesen", number).
  - 2.1.18 "A népesség állampolgárság, születési ország és nemek szerint, 2011" (population by citizenship,
    country of birth and sex, 2011). The block "Összesen" (both sexes), column "Összesen" (all citizenships) is
    used.
- **Download date**: 2026-12-04
- **Licence**: https://www.ksh.hu/copyright_eng (HCSO terms of use: content of ksh.hu, including tables, is
  published under Creative Commons Attribution 4.0 International, CC BY 4.0; source to cite: "Source: HCSO /
  ksh.hu"). Small files, versioned.
- **Reference dates**: 1 February 2001 and 1 October 2011 (census days). "–" = zero.
- **Use**: country of birth of Hungary in 2001 and 2011 for the timeline (QUESTIONS.md Q84); whole country only.
  Transform: `pipeline/transform_ksh_hungary_birthplace_timeline.py`.
- **Files** (size, SHA-256, URL):
  - `page.html` (41055 bytes) — e2e7a9056ed22e20e904b608ed78f11387d28c123afa28739f6aa5548b2375c9 — https://www.ksh.hu/nepszamlalas/tablak_demografia
  - `04_01_01_09.xls` (29696 bytes) — acc84c1e89338a8531396b781acd4ff4ebd7c01b7727afa896eababe219635e7 — https://www.ksh.hu/nepszamlalas/docs/tablak/demografia/04_01_01_09.xls
  - `04_02_01_18.xls` (33792 bytes) — 66e845958cfe5e49647759eaaa7673421f2c0c96e75beb160fc71dbebd4f1d7f — https://www.ksh.hu/nepszamlalas/docs/tablak/demografia/04_02_01_18.xls
