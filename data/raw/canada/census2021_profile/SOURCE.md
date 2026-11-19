# Statistics Canada — Census Profile, 2021 Census of Population (census divisions)

- **File**: `98-401-X2021004_eng_CSV.zip` (catalogue 98-401-X2021004, "Census Profile, 2021 - Census Divisions",
  comprehensive download, CSV, English). Release date 2022-12-15.
  SHA-256: `c52d08ee5035c2240795b154a9692de8cc53dd488d2a5137f0d1bde4c325cd97`.
- **Download page**: https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/download-telecharger.cfm?Lang=E
  (section "Comprehensive download files", geographic level "Census divisions (CDs)").
- **Downloaded**: 2026-11-18, **by hand in a web browser** by the project owner. The page sits behind a
  Cloudflare challenge that rejects automated clients, so there is no download script; to refresh it, repeat
  the manual download and replace the zip (see QUESTIONS.md, Q6).
- **Licence**: Statistics Canada Open Licence (https://www.statcan.gc.ca/en/reference/licence).
- **Reference year**: 2021 (Census day, 11 May 2021).
- **How to cite**: Statistics Canada. 2022. Census Profile. 2021 Census. Statistics Canada Catalogue
  no. 98-316-X2021001. Ottawa. Released December 15, 2022.
- **Contents**: `98-401-X2021004_English_CSV_data.csv` (one row per census division × characteristic;
  293 census divisions, matching `data/boundaries/CA2021_census_division.*`), `*_English_meta.txt`
  (definitions, footnotes, symbols), `*_Geo_starting_row.CSV`, `README_meta.txt`. Encoding: Latin-1.
- **Disclosure control**: counts are randomly rounded and some cells are suppressed (`x`, `F`, `..`);
  see the metadata file. Suppressed cells are never estimated (rule 3).
