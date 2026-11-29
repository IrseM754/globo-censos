# Armstat — Migration Snapshot of the Republic of Armenia, 2024 (ILCS 2024), table 5

- **Publisher**: Statistical Committee of the Republic of Armenia (Armstat).
- **Publication**: "Migration Snapshot of the Republic of Armenia, 2024" (English edition), https://armstat.am/file/article/migration_profile__2024_en.pdf
- **Table used**: Table 5 "Distribution of the Permanent Resident Population by Country of Birth (2024)", column
  "Absolute Numbers": Republic of Armenia (of which: Yerevan; RA Regions (Marzes)), Karabakh, Russian Federation,
  Ukraine, Other CIS Countries, Georgia, Other European Countries, Syrian Arab Republic, Other Countries; total
  3 095 429 ("Total Population Framework").
- **Survey**: Integrated Living Conditions Survey (ILCS) 2024, private households (5 184 selected), weighted with
  Armstat's population weights ("based on weighted population estimates"); question 1.06 (place of birth) of the
  household roster. **Republic of Armenia as a whole only**.
- **Reference year**: 2024.
- **Download date**: 2026-11-29
- **Licence**: no open licence. The website states "By using the website, please refer to Statistical Committee RA"
  and "All rights reserved". The figures are shown citing Armstat; **the PDF and its text are not versioned**
  (CLAUDE.md: sources without a clear licence), regenerate them with this script. Asking Armstat for permission is
  left to Phase 7.
- **Files** (not versioned):
  - `migration_profile__2024_en.pdf` — https://armstat.am/file/article/migration_profile__2024_en.pdf (882293 bytes, SHA-256 5b8653e35ab62a934080e0b46e20531e2bc346cb9d8f1b3f4197f8f5a61def70)
  - `migration_profile__2024_en.txt` — text of the PDF by `pdftotext -layout` (pdftotext version 4.00) (107015 bytes, SHA-256 3be1c0f5fd32ff6338db606ee24faad2bf5d886497406d03120161c5709f95ef)
- **Reproduce**: `pipeline/download_armstat_ilcs2024.py` + `pipeline/transform_armstat_ilcs2024.py`
  -> `data/processed/armenia_armstat_ilcs2024.csv` (geometry: `data/boundaries/AMADM2024.*`, Armenia as one unit).
