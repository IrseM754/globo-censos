# SSO — Census of Population, Households and Dwellings in the Republic of Macedonia, 2002 (timeline)

- **Publisher**: State Statistical Office of the Republic of North Macedonia (SSO; then "of the Republic of Macedonia").
- **Reference date**: 31 October 2002, 24:00 (census moment); reference year 2002.
- **Download date**: 2026-12-02
- **Licence**: no reuse licence found (as for the 2021 census, QUESTIONS.md Q15): shown citing the SSO ("Census of
  Population, Households and Dwellings in the Republic of Macedonia, 2002"); **raw files not versioned**
  (`*.json`, `*.pdf`, `*.txt`); regenerate with `pipeline/download_makstat_north_macedonia_census2002_timeline.py`.
- **Sources**:
  - MakStat PxWeb https://makstat.stat.gov.mk/PXWeb/api/v1/{en|mk}/MakStat/ (`en`/`mk`), "Census of population 2002 by municipality", table 03 "Total population according
    the ethnic affiliation, Census 2002": Republic, City of Skopje and the 84 municipalities of the 2004 territorial
    organisation (second edition of the census, Book XIII). `<name>.meta.json` = metadata, `<name>.json` = JSON-stat 2
    extract with every item.
  - Census 2002 final data, Book X "Total population according to the ethnic affiliation, mother tongue and religion"
    (by settlements, 1996 territorial organisation) and Book IX "Total population in the country according to the
    migrational, vital and ethnic characteristics" (Table 13: ethnic affiliation and citizenship, by municipality of
    1996): bilingual PDFs, converted with `pdftotext -table -enc UTF-8` (pdftotext version 4.00). Only the Republic rows are used.
  - MakStat PxWeb population estimates based on the 2002 census, tables 174 (84 municipalities) and 124 (80
    municipalities, territorial division after 2013), total sex and age: only used to check that today's Kičevo is the
    union of the 2004 municipalities Kičevo, Drugovo, Zajas, Oslomej and Vraneštica; no figure is taken from them.
- **Files** (not versioned):
  - `eth2002.en.meta.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/PopisNaNaselenie/PopisOpstini/03Popis_op_02_VkNasPoNacPr_ang.px (1813 bytes, SHA-256 68f3daae8d1e0811791bf0c4938201b6f38735cae417e7a7abf10a0c25ce8764)
  - `eth2002.en.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Popisi/PopisNaNaselenie/PopisOpstini/03Popis_op_02_VkNasPoNacPr_ang.px (POST, json-stat2) (5719 bytes, SHA-256 c1261f124d8a3f6e0de38a53f2bd6b88c1e463855714cf5e7da34affda5194f3)
  - `eth2002.mk.meta.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/PopisNaNaselenie/PopisOpstini/03Popis_op_02_VkNasPoNacPr_mk.px (2580 bytes, SHA-256 fc016e6998e02613aacfd753fe8181fad6961fcfd02e2c6261b12729d05b8f79)
  - `eth2002.mk.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/mk/MakStat/Popisi/PopisNaNaselenie/PopisOpstini/03Popis_op_02_VkNasPoNacPr_mk.px (POST, json-stat2) (6487 bytes, SHA-256 c07ee8f54351b3a5c7a581905ce63115165cf3165b468a1ddc9a7edbc9b1e59b)
  - `est_ops84.meta.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Naselenie/ProcenkiNaselenie/ProcenkiPopis2002Arhiva/174_Popis_Ops84_NasPolStar3006_eng.px (2272 bytes, SHA-256 251683e7e010ab8d903c8e8c536b6c37942bf5282b4c1ec448ea9abba9c623b3)
  - `est_ops84.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Naselenie/ProcenkiNaselenie/ProcenkiPopis2002Arhiva/174_Popis_Ops84_NasPolStar3006_eng.px (POST, json-stat2) (8546 bytes, SHA-256 f4e56c7262d46204d0d101c865360096495eb48d01ac881ff81a40d74dbcbf26)
  - `est_ops80.meta.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Naselenie/ProcenkiNaselenie/ProcenkiPopis2002Arhiva/124_Popis_Ops80_NasPolStar3006_eng.px (2244 bytes, SHA-256 c04a85e5699ab985327a12c2e9e0a1d141426f56a0f670996987c347ff06dd99)
  - `est_ops80.json` — https://makstat.stat.gov.mk/PXWeb/api/v1/en/MakStat/Naselenie/ProcenkiNaselenie/ProcenkiPopis2002Arhiva/124_Popis_Ops80_NasPolStar3006_eng.px (POST, json-stat2) (9821 bytes, SHA-256 1e2130d3d454b56506a913a061228aad0b5e0ac96fe0be4ab083d897eac7f913)
  - `knigaX.pdf` — https://www.stat.gov.mk/Publikacii/knigaX.pdf (2292622 bytes, SHA-256 9b132f9ff72c11fa1c3e36cd896ad3301876a3699913bc0372de5d43421457f9)
  - `knigaIX.pdf` — https://www.stat.gov.mk/Publikacii/knigaIX.pdf (2797187 bytes, SHA-256 5cebfa2bdc4bab06470e4aed82c6e79d14f3c35579e0490bec9510f6da75de79)
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_makstat_north_macedonia_census2002_timeline.py`.
