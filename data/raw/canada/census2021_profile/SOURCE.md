# Statistics Canada — Census Profile, 2021 Census of Population (census divisions; Canada, provinces and territories)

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

## Canada, provinces and territories (levels `country` and `province`)

- **File**: `98-401-X2021001_eng_CSV.zip` (catalogue 98-401-X2021001, "Census Profile, 2021 - Canada, provinces and
  territories", comprehensive download, CSV, English; members dated 2022-12-07). One row per geography ×
  characteristic for Canada (`ALT_GEO_CODE` 01, DGUID `2021A000011124`, GEO_LEVEL "Country") and the 13 provinces and
  territories (2-digit PRUID). Same characteristics (IDs and names) as the census-division file (checked by
  `pipeline/transform_statcan_profile2021.py`). Encoding: Latin-1.
  SHA-256: `6cfd0268e768ea1177f4d95fe08dc617cd552b44eee907a3eda69ee24abd078b`.
- **Original StatCan URL**: https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/download-telecharger/comp/GetFile.cfm?Lang=E&FILETYPE=CSV&GEONO=001
- **Downloaded**: 2026-12-03 from the Internet Archive Wayback Machine capture of that exact URL (timestamp
  20230107203058, `id_` mode = the bytes StatCan served; the June 2023 capture has the same digest), because the
  StatCan site rejects automated clients (Q6). Checked against the Wayback CDX SHA-1 digest
  (`J46ZJ44CHRDB4GKAGTCP7JATSHHY5A7Z`) and the SHA-256 above by `pipeline/download_statcan_census_timeline.py`.
- **Licence / reference date / disclosure control**: as above (Statistics Canada Open Licence; 11 May 2021; random
  rounding, suppressed cells never estimated).
- **Use**: the published figures for Canada and each province/territory, never sums of census divisions.
