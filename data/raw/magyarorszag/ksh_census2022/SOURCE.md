# KSH — Population Census 2022 (Népszámlálás 2022): settlement data on ethnicity, mother tongue, language used with family/friends and religion (Hungarian Central Statistical Office)

- **Page**: https://nepszamlalas2022.ksh.hu/adatbazis/ (census database, dataflow WBS003 "A népesség adatai
  településenként" / "Population data by settlement"); the page is a JavaScript application that reads the JSON API
  below (endpoints taken from its `app.js`).
- **API version**: V67 (from https://nepszamlalas2022.ksh.hu/api/version on the download date)
- **URLs**:
  - https://nepszamlalas2022.ksh.hu/api/structure/WBS003/V67
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2022,TERUL_GEO5,TEL_SZ_ADAT:VALLAS_V1+RE_C+RE_RC+RE_GC+RE_CA+RE_LU+RE_OC+RE_CD+RE_J+RE_OCD+RE_NOT+RE_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2022,TERUL_GEO5,TEL_SZ_ADAT:EG+EG_HU+EG_D+EG_BU+EG_GI+EG_GR+EG_CR+EG_PO+EG_GE+EG_AR+EG_RO+EG_RU+EG_SE+EG_SK+EG_SL+EG_UK+EG_O+EG_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2022,TERUL_GEO5,TEL_SZ_ADAT:MT+MT_HU+MT_D+MT_BU+MT_GI+MT_GIR+MT_GIB+MT_GR+MT_CR+MT_PO+MT_GE+MT_AR+MT_RO+MT_RU+MT_SE+MT_SK+MT_SL+MT_UK+MT_O+MT_NA
  - https://nepszamlalas2022.ksh.hu/api/dataflows/WBS003/V67/d/TIME_PERIOD:2022,TERUL_GEO5,TEL_SZ_ADAT:FMF+FMF_HU+FMF_D+FMF_BU+FMF_GI+FMF_GIR+FMF_GIB+FMF_GR+FMF_CR+FMF_PO+FMF_GE+FMF_AR+FMF_RO+FMF_RU+FMF_SE+FMF_SK+FMF_SL+FMF_UK+FMF_O+FMF_NA
- **Download date**: 2026-11-19
- **Licence**: https://nepszamlalas2022.ksh.hu/felhasznalasi-feltetelek (KSH terms of use: all content of nepszamlalas2022.ksh.hu, including tables, is published under Creative Commons Attribution 4.0 International (CC BY 4.0); source to cite: "Forrás: KSH / ksh.hu"). Raw files **not versioned** because of their size (~25 MB); regenerate with the script.
- **Reference year**: 2022 (census reference date 1 October 2022; resident population).
- **Layout**:
  - `structure_WBS003.json`: SDMX-JSON 2.0 structure message. Codelist `CL_TERUL_GEO5` = territories
    (`HU` country; 4-character NUTS2 regions `HU11`…`HU33`; 5-character NUTS3 counties `HU110`…`HU333`;
    3-digit districts (járás, incl. the 23 Budapest districts); 5-digit KSH settlement codes = GISCO LAU
    `HU_<code>`), each with its `parent`. Codelist `CL_TEL_SZ_ADAT` = items with Hungarian (`hu`) and English
    (`en`) labels; a group code (`VALLAS_V1`, `EG`, `MT`, `FMF`) is the total population.
  - `WBS003_<group>.json`: list of observations `{OBS_STATUS, OBS_VALUE, TIME_PERIOD, TERUL_GEO5,
    TEL_SZ_ADAT}`; `OBS_STATUS` "Q" = "Hiányzó érték; kitörölték" (missing value; suppressed), with
    `OBS_VALUE` null (statistical disclosure control; the smallest published non-zero value is 3).
  - Religion (`VALLAS_V1`): one answer per person (voluntary question): Katolikus (of which római katolikus,
    görögkatolikus), Református, Evangélikus, Ortodox keresztény, Más keresztény felekezet, Izraelita, Más
    vallási közösséghez…, Vallási közösséghez… nem tartozó, Nem válaszolt; these add up to the total.
  - Nationality (`EG`), mother tongue (`MT`), language with family/friends (`FMF`): each person could give up to
    two answers (e.g. Hungarian and German), so the items add up to more than the population; `*_D` (domestic
    nationalities) and `*_GI` in MT/FMF (= Romani or Boyash, split into `*_GIR`/`*_GIB`) are subtotals.
- **Files** (not versioned):
  - `structure_WBS003.json` (1031027 bytes, SHA-256 e8a692d237b3608f00f04d9fef46e990647aa9b4dcb96cc1abd68fe26e410a2f)
  - `WBS003_VALLAS_V1.json` (4138861 bytes, SHA-256 f5cb14e65083047945e6a415cb471ec5c25736bf58f76c273ef35ac0294e7b21)
  - `WBS003_EG.json` (6136570 bytes, SHA-256 455ae745e0513553158f72e9f7623a246fb164f3d998ce0e2b55991890a44bb0)
  - `WBS003_MT.json` (6818045 bytes, SHA-256 097bc6b9ce78df113badd80f5a824da237fc171ba63479d6904ec96f928cd0b7)
  - `WBS003_FMF.json` (6889802 bytes, SHA-256 438e182423f172ae537b6dfc3277aecd91f3de0220056627072ca2d2481bd995)
- Transform: `pipeline/transform_ksh_hungary.py`.
