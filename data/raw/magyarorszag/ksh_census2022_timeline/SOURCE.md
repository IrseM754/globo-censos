# KSH — Population Censuses 2011 and 2001 by settlement, from the census database of the 2022 census (timeline)

- **Page**: https://nepszamlalas2022.ksh.hu/adatbazis/ (dataflow WBS003 "A népesség adatai településenként" /
  "Population data by settlement", periods 2011 and 2001); same JSON API as `../ksh_census2022/SOURCE.md`.
- **API version**: V67
- **URLs**:
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2011,TERUL_GEO5,TEL_SZ_ADAT:VALLAS_V1+RE_C+RE_RC+RE_GC+RE_CA+RE_LU+RE_OC+RE_CD+RE_J+RE_OCD+RE_NOT+RE_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2011,TERUL_GEO5,TEL_SZ_ADAT:EG+EG_HU+EG_D+EG_BU+EG_GI+EG_GR+EG_CR+EG_PO+EG_GE+EG_AR+EG_RO+EG_RU+EG_SE+EG_SK+EG_SL+EG_UK+EG_O+EG_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2011,TERUL_GEO5,TEL_SZ_ADAT:MT+MT_HU+MT_D+MT_BU+MT_GI+MT_GIR+MT_GIB+MT_GR+MT_CR+MT_PO+MT_GE+MT_AR+MT_RO+MT_RU+MT_SE+MT_SK+MT_SL+MT_UK+MT_O+MT_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2011,TERUL_GEO5,TEL_SZ_ADAT:FMF+FMF_HU+FMF_D+FMF_BU+FMF_GI+FMF_GIR+FMF_GIB+FMF_GR+FMF_CR+FMF_PO+FMF_GE+FMF_AR+FMF_RO+FMF_RU+FMF_SE+FMF_SK+FMF_SL+FMF_UK+FMF_O+FMF_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2001,TERUL_GEO5,TEL_SZ_ADAT:VALLAS_V1+RE_C+RE_RC+RE_GC+RE_CA+RE_LU+RE_OC+RE_CD+RE_J+RE_OCD+RE_NOT+RE_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2001,TERUL_GEO5,TEL_SZ_ADAT:EG+EG_HU+EG_D+EG_BU+EG_GI+EG_GR+EG_CR+EG_PO+EG_GE+EG_AR+EG_RO+EG_RU+EG_SE+EG_SK+EG_SL+EG_UK+EG_O+EG_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2001,TERUL_GEO5,TEL_SZ_ADAT:MT+MT_HU+MT_D+MT_BU+MT_GI+MT_GIR+MT_GIB+MT_GR+MT_CR+MT_PO+MT_GE+MT_AR+MT_RO+MT_RU+MT_SE+MT_SK+MT_SL+MT_UK+MT_O+MT_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2001,TERUL_GEO5,TEL_SZ_ADAT:FMF+FMF_HU+FMF_D+FMF_BU+FMF_GI+FMF_GIR+FMF_GIB+FMF_GR+FMF_CR+FMF_PO+FMF_GE+FMF_AR+FMF_RO+FMF_RU+FMF_SE+FMF_SK+FMF_SL+FMF_UK+FMF_O+FMF_NA
- **Download date**: 2026-12-01
- **Licence**: https://nepszamlalas2022.ksh.hu/felhasznalasi-feltetelek (KSH terms of use: all content of nepszamlalas2022.ksh.hu, including tables, is published under Creative Commons Attribution 4.0 International (CC BY 4.0); source to cite: "Forrás: KSH / ksh.hu"). Raw files **not versioned** because of their size; regenerate with
  `pipeline/download_ksh_hungary_timeline.py`.
- **Reference dates**: 1 October 2011 and 1 February 2001 (census days).
- **Layout**: as the 2022 files (structure message with the territories and items in Hungarian and English; one list
  of observations per variable group and year).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform: `pipeline/transform_ksh_hungary_timeline.py`.
- **Files** (SHA-256):
  - `structure_WBS003.json` (1031027 bytes) — e8a692d237b3608f00f04d9fef46e990647aa9b4dcb96cc1abd68fe26e410a2f
  - `WBS003_VALLAS_V1_2011.json` (4139019 bytes) — e73016f196b7a0ce36df29461e743d9161a82a485ba0cb743d2adfba00747b39
  - `WBS003_EG_2011.json` (6136899 bytes) — 821f5a055417c01ce54704dd0d3f330c15a62b5fdc57c010ebc20387426f927d
  - `WBS003_MT_2011.json` (6130890 bytes) — 69d2e28aa05fc3b1636ccb3614cfc9319e6f8cde664787fa2ef5850a544936f2
  - `WBS003_FMF_2011.json` (6194537 bytes) — 70312501e5dadec2fd675e5f411b8dcc9e72cb853d121a2427212a18e2dfcdf6
  - `WBS003_VALLAS_V1_2001.json` (4140295 bytes) — 5adcd9d29604a1c86da15391756529893728cc38fe030582689f555e06b39962
  - `WBS003_EG_2001.json` (6135195 bytes) — 9368c8d8b07a4d3a9e3d99d4fd3ed36a2ba6614bb743c6203dc6233fbf8ddde8
  - `WBS003_MT_2001.json` (6132257 bytes) — d0b066795f8a7e56a7f5ccbeb4cfd57fd477c354e0e17499139b1ab096f70c9b
  - `WBS003_FMF_2001.json` (6194128 bytes) — e96c25c0adc2e1bdae7c301831f3a9dd586827291ab37628d7cc2c58b4cdb983
