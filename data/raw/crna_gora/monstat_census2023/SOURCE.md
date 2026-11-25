# MONSTAT — 2023 Census of Population, Households and Dwellings: final results, releases II and III (Statistical Office of Montenegro)

- **Source pages**: https://www.monstat.org/eng/page.php?id=1990&pageid=1758 (English) · https://www.monstat.org/cg/page.php?id=2282&pageid=1992 (Montenegrin)
- **Download date**: 2026-11-18
- **Licence**: no reuse licence is stated on the release pages; the site footer reads "Copyrights © 2025 All
  Rights Reserved by MONSTAT" (checked 2026-11-18). The tables are published openly for download. Source cited as:
  Statistical Office of Montenegro (MONSTAT), 2023 Census. Redistribution terms are an open question (QUESTIONS.md Q14).
- **Raw files not versioned** (no clear reuse licence; QUESTIONS.md Q14 = B): regenerate with `pipeline/download_monstat_montenegro.py`. Only aggregated figures are shown, citing MONSTAT.
- **Reference year**: 2023 (census reference moment 31 October 2023, midnight).
- **Files** (saved as published; regenerate with `pipeline/download_monstat_montenegro.py`):
  - `release_II_CG.xlsx` — https://www.monstat.org/uploads/files/popis%202021/saopstenja/TABELA_Popis%20stanovnistva%202023%20II_CG.xlsx (50033 bytes, SHA-256 c0cf062f1c4c96452d8f6709f0dbb4fbcc27770ebca0096154a05a6fd731a1b9)
  - `release_II_ENG.xlsx` — https://www.monstat.org/uploads/files/popis%202021/saopstenja/TABELA_Popis%20stanovnistva%202023%20II_ENG.xlsx (49792 bytes, SHA-256 7fca1d35f8fc5577d4672f6323da18541b6ccbcc7ff7137f9f647274949642cd)
  - `release_III_CG.xlsx` — https://www.monstat.org/uploads/files/popis%202021/saopstenja/TABELA_Popis%20stanovnistva%202023%20III_CG.xlsx (24820 bytes, SHA-256 c0c4b2ec241f2b70a25241a723052faf5cd355d332fb6ace5cae0a17e22194a5)
  - `release_III_ENG.xlsx` — https://www.monstat.org/uploads/files/popis%202021/saopstenja/TABELA_Popis%20stanovnistva%202023%20III_ENG.xlsx (24782 bytes, SHA-256 ddae0cfa61140fa6ba5352b92ab1faad9d41a7e744c6d82ab2e0ecbbdedacae6)
- **Tables used** (transform: `pipeline/transform_monstat_montenegro.py`); only the column "Montenegro"
  (Crna Gora, whole country) is read, which has no suppressed cells:
  - Release II, Table 1: national, i.e. ethnic affiliation -> `ethnicity` (the sub-row "of which Bokelji" is a
    subset of "Regional affiliation" and is excluded from the partition)
  - Release II, Table 2: religion -> `religion`
  - Release II, Table 3: mother tongue -> `mother_tongue`
  - Release II, Table 4: language usually spoken -> `language_usually_spoken` (sub-row "of which Bokeljski" excluded)
  - Release III, Table 1: citizenship (Montenegrin / Montenegrin and foreign / foreign / stateless / no response) -> `citizenship`
  - Release III, Table 4: foreign citizens by country -> `citizenship_country` = Table 1 with its category
    "Citizenship of foreign country" replaced by the Table 4 countries, which add up exactly to it (46 878;
    checked by the transform). Table 4's "No response" (country of foreign citizenship not stated) is kept
    as "Državljanstvo strane države – bez odgovora" / "Citizenship of foreign country – no response".
- **Labels**: `category` keeps the Montenegrin label of the _CG edition; the English label comes from the same
  cell of the _ENG edition (rows/columns are identical in both editions; checked by the transform).
- **Geography**: Montenegro is a single region at every NUTS level (NUTS2024 ME, ME00, ME000), so the national
  figures are written for NUTS0, NUTS2 and NUTS3. The 25 municipalities (LAU) are in the files but not used yet
  (no LAU geometry).
