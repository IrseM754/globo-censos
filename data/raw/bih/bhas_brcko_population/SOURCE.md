# BHAS — population estimate of Brčko District, 31 Dec 2025

- **Publisher**: Agencija za statistiku Bosne i Hercegovine (Agency for Statistics of Bosnia and Herzegovina,
  BHAS), Podružnica/Ekspozitura Brčko (branch office Brčko).
- **Publication**: bulletin "DEMOGRAFIJA u Brčko distriktu BiH 2021 - 2025. godina" (yearly, Bosnian).
- **File**: `BRC_07_2025_Y4_1_BS.pdf` — https://bhas.gov.ba/data/Publikacije/Bilteni/2026/BRC_07_2025_Y4_1_BS.pdf (2044215 bytes, SHA-256 6013564cd651933ac291905e49aaaab6b1f42513e7eef1718ddfba02ff9b7e66).
- **Reference date**: 31 December 2025 (age table "Procjena na dan 31.12.2025"); table "Procjena broja
  stanovnika 2005-2025. godina na osnovu rezultata Popisa stanovništva, domaćinstava i stanova u BiH 2013.
  godine (bez podataka o vanjskim migracijama)", newest year row. The bulletin's preface: estimates based on the
  2013 census (30 Sep 2013), vital statistics and internal migration in Brčko District; **without external
  migration data**.
- **Download date**: 2026-11-27
- **Licence**: no open licence stated; the bulletin requires citing the source ("Obavezni ste da prilikom
  dozvoljenih radnji, u svom proizvodu ili aplikaciji navedete izvor podataka") → shown citing BHAS; the PDF is
  **not versioned** (regenerate it with the script).
- **Variable**: estimated total population of Brčko District = 79949 (male + female sum exactly to it, and the
  age table repeats it; checked). Shown as the total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: NUTS 2024 `BA03` (Brčko District). The Federation of BiH (`BA01`), Republika Srpska (`BA02`) and
  Bosnia and Herzegovina as a whole (`BA`) are not covered by this source.
- **Reproduce**: `pipeline/download_bhas_brcko_population.py` → `data/processed/population/bih_bhas_brcko_population.csv`.
