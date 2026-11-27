# RZS RS — mid-year population estimate of Republika Srpska, 2025

- **Publisher**: Републички завод за статистику Републике Српске (Republika Srpska Institute of Statistics),
  Banja Luka; department for population statistics.
- **Release**: "Процјене становништва / Population estimates" (annual release, population statistics), edition
  folder https://www.rzs.rs.ba/static/uploads/saopstenja/stanovnistvo/procene_stanovnistva/2013-2025/ (release PDF and workbook; the server lists the editions).
- **File**: `Procjene_Stanovnistva_2013_2025.xlsx` — https://www.rzs.rs.ba/static/uploads/saopstenja/stanovnistvo/procene_stanovnistva/2013-2025/Procjene_Stanovnistva_2013_2025.xlsx (599389 bytes, SHA-256 029ce3955a4bf5869d0dfc0eaa2b45d08c23308af33e70db5486c0f5e5fabf32).
- **Reference date**: mid-year 2025 (the average estimated population of 2025, as the release defines the
  mid-year estimate); sheet "Tabela_1", newest year column. Estimates based on the 2013 census plus births, deaths
  and internal migration.
- **Download date**: 2026-11-27
- **Licence**: the release states "These data can be used provided the source is acknowledged" → versioned.
- **Variable**: estimated total population of Republika Srpska = 1105469 (row "УКУПНО / TOTAL"; male + female sum
  exactly to it, checked). Shown as the total population in the tooltip and panel (Phase 0c F2, QUESTIONS.md
  Q58.3), never mixed with the shares of the map modes.
- **Geography**: NUTS 2024 `BA02` (Republika Srpska). The Federation of BiH (`BA01`), Brčko District (`BA03`) and
  Bosnia and Herzegovina as a whole (`BA`) are not covered by this source.
- **Reproduce**: `pipeline/download_rzs_rs_population.py` → `data/processed/population/bih_rzs_rs_population.csv`.
