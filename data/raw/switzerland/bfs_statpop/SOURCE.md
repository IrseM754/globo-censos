# FSO — Population and Households Statistics (STATPOP): permanent resident population by commune, citizenship and place of birth (Federal Statistical Office, Switzerland)

- **API**: FSO PxWeb, https://www.pxweb.bfs.admin.ch/api/v1/{lang}/px-x-0102010000_104/px-x-0102010000_104.px (table `px-x-0102010000_104`, "Permanent and non permanent resident population by Year, Canton (-) /
  District (>>) / Commune (......), Population type, Place of birth and Citizenship"); English (`en`) labels, German
  (`de`) metadata kept for the original category names.
- **Commune mutations**: https://www.agvchapp.bfs.admin.ch/api/communes/mutations?startPeriod=01-01-2024&endPeriod=31-12-2025&includeTerritoryExchange=true (FSO historicised commune register, CSV).
- **Download date**: 2026-11-20
- **Licence / terms**: FSO terms of use; the FSO's published data tables carry the code OPEN-BY ("Open use. Must
  provide the source"), but the PxWeb table itself states no terms. Source to cite: Federal Statistical
  Office (FSO), Population and Households Statistics (STATPOP). Raw files are not versioned (regenerate with
  `pipeline/download_bfs_switzerland.py`).
- **Reference year**: 2025 (permanent resident population on 31 December 2025; register-based, not a sample).
- **Extracts** (JSON-stat 2, year = 2025, population type = permanent resident population, every
  canton/district/commune, split into chunks of regions because the API refuses extracts above ~100 000 cells):
  - `citizenship.partNN.json`: every citizenship (203 values: Switzerland, each country, stateless, "not attributable
    according to current borders", "no indication"), place of birth = total.
  - `birthplace.partNN.json`: place of birth (In Switzerland / Abroad), citizenship = total.
- **Geography**: the region dimension mixes Switzerland (`8100`), cantons (two-letter code), districts (`>>`) and
  communes (`......<FSO number>`), in the commune state of the latest year in the table. GISCO LAU 2024 uses
  `CH_CH<FSO number zero-padded to 4>`; communes changed by mutations since 1 January 2024 (`mutations.csv`) do not
  match their LAU 2024 polygon; they are mapped on derived polygons (dissolved LAU 2024 communes of each mutation,
  boundary version CHMERGE2025, `pipeline/transform_boundaries_switzerland_mergers.py`).
- **Files**:
  - `px-x-0102010000_104.meta.en.json` (75076 bytes, SHA-256 f0ac153f597d95d861c9618096e30c29940d004063ae9902e0079ddc0bdfaeea)
  - `px-x-0102010000_104.meta.de.json` (75184 bytes, SHA-256 c93a1b627fdc2a97cc83a9554a2e0c411365f368ef4f9adc052ac7708bef33f0)
  - `citizenship.part01.json` (196231 bytes, SHA-256 522b5baece30681cdb2bfc4ec9296ef86dbbd3ed54ae5dd0069d85cb48a36090)
  - `citizenship.part02.json` (193737 bytes, SHA-256 67eb0036590353ee40c42fb403c28a2c54ea5ea541a50875d48a41c31b5d3940)
  - `citizenship.part03.json` (194621 bytes, SHA-256 e28bad74cc919331ba8ca78c2d21dc801352dae2d80eaee82c52269bb040e561)
  - `citizenship.part04.json` (193109 bytes, SHA-256 46be83d73ea186d265fc4ab048b317521e554159299220199a2094884326a979)
  - `citizenship.part05.json` (191138 bytes, SHA-256 2d63267c62a4050bd157dbd5d3f2d853170ed05ecd8e78e1c33fc6e3d88e6e3c)
  - `citizenship.part06.json` (157656 bytes, SHA-256 7e8dd19b730a391a3f8ea3298b936ec5544ed08ad36134315b91aa0ab37c69f3)
  - `birthplace.part01.json` (129608 bytes, SHA-256 d27f8c752dd9e28bf228722a7dad8e839c868bfda77878592b6b253c1d9da135)
  - `mutations.csv` (5131 bytes, SHA-256 a4dd3e667553c22fd81573258803ec062e9083693fd930ae32ed260c7d8a74f0)
- Transform: `pipeline/transform_bfs_switzerland.py`.
