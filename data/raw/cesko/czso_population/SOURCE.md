# ČSÚ — Population by sex (DataStat open dataset OBY02A), newest year 2026-01-01

- **Publisher**: Český statistický úřad (ČSÚ, Czech Statistical Office), DataStat database, product 132000
  "Obyvatelstvo - stav a věková struktura" (https://csu.gov.cz/produkty/spv_oby02_cr), which replaced the
  publication "Počet obyvatel v obcích k 1. 1." from 18 May 2026 (last edition: 1 January 2025).
- **Dataset**: Počet obyvatel podle pohlaví — Počet obyvatel podle pohlaví k 1. 1., 1. 7. a 31. 12., v územním třídění až do úrovně obcí od roku 2000. (catalogue record https://data.csu.gov.cz/opendata/sady/OBY02A; documentation https://data.csu.gov.cz/datastat/info/SADA/OBY02A).
- **URLs**: data https://data.csu.gov.cz/opendata/sady/OBY02A/distribuce/csv; CSV schema https://data.csu.gov.cz/opendata/sady/OBY02A/schema/csv.
- **Temporal coverage** (catalogue record): 2000-01-01 to 2026-01-01.
- **Selection**: the whole dataset as published (indicators: population at 1 January, 1 July and 31 December; sex
  total / men / women; every year from 2000; Czechia, cohesion regions, kraje, okresy, ORP and municipalities).
- **Download date**: 2026-11-27
- **Licence / terms of use** (catalogue record of the CSV distribution): no copyrighted work, not a database protected
  by copyright or by the sui generis right, no personal data (data.gov.cz terms "neobsahuje autorská díla", "není
  autorskoprávně chráněnou databází", "není chráněna zvláštním právem pořizovatele databáze") → free reuse; source
  cited as ČSÚ.
- **Files**:
  - `OBY02A.csv.gz` — the CSV as downloaded, gzip-compressed (195 MB uncompressed); NOT versioned (size),
    regenerate with `pipeline/download_czso_population.py`; SHA-256 of the uncompressed CSV: 9bdbb8df3bbfc0d45e3706cc15b0ed8c032c19a457d427bd1ce3d18f0016b243
  - `OBY02A.dataset.json` — catalogue record (versioned), SHA-256 4c5b62ac6860c63304de529915ea7f38e89c36d2c6ccf657f45ff5549ed59c43
  - `OBY02A.schema.json` — CSV schema (versioned), SHA-256 a27a1cc2fc0c96e63780b5806bec7febb11a744b07684f9ad5653b6af41db080
- **Used for** (`pipeline/population_czso_czechia.py`): total population at 1 January of the newest year of Czechia
  (NUTS 0), the cohesion regions (NUTS 2), the kraje (NUTS 3) and the municipalities (LAU 2024), shown in the tooltip
  and panel (Phase 0c F2), never mixed with the map shares.
