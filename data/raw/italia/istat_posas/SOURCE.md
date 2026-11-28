# ISTAT — Popolazione residente per età e sesso al 1° gennaio (demo.istat.it, POSAS)

- **Page**: https://demo.istat.it/app/?i=POS&l=it («Popolazione residente per sesso, età e stato civile al 1° gennaio», tab «Area download»).
  Files: `https://demo.istat.it/data/posas/POSAS_<year>_it_<Comuni|Province|Regioni>.zip`.
- **Download date**: 2026-11-28
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes
  (https://www.istat.it/note-legali/); source: Istat, demo.istat.it.
- **Reference date**: 1 January 2026. Resident population; the page states that the population by age and
  sex at 1 January 2026 is an estimate consistent with the census results and the provisional demographic
  balance of 2025, and that its territorial distribution follows that balance.
- **Content**: one row per territory × single year of age (0–100) and the row Età = 999 (all ages), with
  Totale maschi, Totale femmine, Totale. Territories: municipalities (6-digit ISTAT code, the LAU code),
  provinces (3 digits) and regions (2 digits). Used only for the total population (F2 field).
- **Files**:
  - `POSAS_2026_it_Comuni.zip` (4579670 bytes, SHA-256 910639e5f7b1bb8256637eee824655ba76fb8459670c9559fea1ac0922667eac; contains `POSAS_2026_it_Comuni.csv`)
  - `POSAS_2026_it_Province.zip` (109070 bytes, SHA-256 e043a3172965174f2d368d4f5dca75ed562819c5ee05a3715e4c7b6a24810385; contains `POSAS_2026_it_Province.csv`)
  - `POSAS_2026_it_Regioni.zip` (23706 bytes, SHA-256 b8d7b8c98e5dc21798aa9b4d6e91b0fe2bf283e9e0998add6ef76a6d27cf4dad; contains `POSAS_2026_it_Regioni.csv`)
- **Reproduce**: `pipeline/download_istat_posas.py`; then `pipeline/population_istat_italy.py`.
