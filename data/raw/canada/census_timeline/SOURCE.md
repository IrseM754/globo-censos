# Statistics Canada — older census profiles by census division, province/territory and Canada (2016, 2011 Census, 2011 NHS, 2006, 2001, 1996)

Older years for the timeline (QUESTIONS.md Q84); the 2021 figures stay in `canada/census2021_profile`. The 1996
Census is the newest census before 2001: what the timeline shows at its first year, 2000 (QUESTIONS.md Q125).

## How the files were obtained

The files are Statistics Canada's own comprehensive-download files, byte for byte. `www12.statcan.gc.ca` sits behind
a Cloudflare challenge that rejects automated clients (QUESTIONS.md Q6), so they were fetched on **2026-12-02** from
the **Internet Archive Wayback Machine** captures of the exact StatCan download URLs (`id_` mode = the original bytes
as StatCan served them; most captures were made by the Archive-It crawl of Government of Canada sites). Each file
matches the SHA-1 digest recorded by the Wayback CDX index at crawl time, and its SHA-256 is pinned below and in
`pipeline/download_statcan_census_timeline.py` (which re-fetches and checks them). To refresh from StatCan itself,
download the same files by hand in a browser from the original URLs and compare the SHA-256.

| file | content | original StatCan URL | capture | SHA-256 |
|---|---|---|---|---|
| `98-401-X2016060_eng_CSV.zip` (9.1 MB) | Census Profile, 2016 Census — census divisions (catalogue 98-401-X2016060, release date in the metadata "11 June 19"; CSV + `*_meta.txt` with the hierarchy and footnotes). UTF-8 with BOM. Same digest in every capture 2019-06 to 2026-03 (= the file StatCan still serves). | https://www12.statcan.gc.ca/census-recensement/2016/dp-pd/prof/details/download-telecharger/comp/GetFile.cfm?Lang=E&FILETYPE=CSV&GEONO=060 | 2019-06-26 19:47:58 | `23068cda624a9eabe4db950768c442e2568a4920a7d71b772d0422a87eb5adbe` |
| `98-316-XWE2011001-701_CSV.zip` (1.5 MB) | Census Profile, 2011 Census — census divisions (98-316-XWE2011001, geographic level 701). "Released May 21 2014" (file's citation). Latin-1. | http://www12.statcan.gc.ca/census-recensement/2011/dp-pd/prof/details/download-telecharger/comprehensive/comp_download.cfm?LANG=E&CTLG=98-316-XWE2011001&FMT=CSV701 | 2017-07-21 15:33:42 | `240ea5a1c66402ab6e6686eb6fc84185881f40f69e44b8bf9cef1a9af626f169` |
| `99-004-XWE2011001-701_CSV.zip` (3.9 MB) | NHS Profile, 2011 National Household Survey — census divisions (99-004-XWE2011001, level 701), with the list of divisions excluding incompletely enumerated reserves (`-DQ.CSV`). Latin-1. (An older 2014 capture has a different digest; the 2017 one includes the 2016 DQ file.) | http://www12.statcan.gc.ca/nhs-enm/2011/dp-pd/prof/details/download-telecharger/comprehensive/comp_download.cfm?LANG=E&CTLG=99-004-XWE2011001&FMT=CSV701 | 2017-07-21 11:02:19 | `a821eba0fd74a933ce208f9e5326077d25e7998751f46165972614a9b3d22578` |
| `94-581-XCB2006001.ZIP` (54.2 MB) | Profile for Canada, Provinces, Territories, Census Divisions and Census Subdivisions, 2006 Census (94-581-XCB2006001), SDMX 2.0 generic XML (`Generic_*.xml` 3.6 GB unpacked + `Structure_*.xml`), prepared 2012-03-08. | http://www12.statcan.gc.ca/open-gc-ouvert/2006/94-581-XCB2006001.ZIP (linked from open.canada.ca) | 2016-04-28 21:09:39 | `1c0c52016b213c0cd6868058ab2496bd5afbeefa87cf3143e406723fa2b93e65` |
| `95F0495XCB2001001.ZIP` (45.2 MB) | Profile for Canada, Provinces, Territories, Census Divisions and Census Subdivisions, 2001 Census (95F0495XCB2001001), SDMX 2.0 generic XML (3.0 GB unpacked), prepared 2012-03-13. | http://www12.statcan.gc.ca/open-gc-ouvert/2001/95F0495XCB2001001.ZIP (linked from open.canada.ca) | 2017-07-20 08:18:55 | `ddc969c67bc460daac841a9a12944496c9e913038132b97ff893bcf6cda7bf6e` |
| `95F0181XDB96001.ZIP` (48.0 MB) | Profile of Census Divisions and Subdivisions, 1996 Census (95F0181XDB96001; also Canada, code 00, and the provinces and territories), SDMX 2.0 generic XML (3.2 GB unpacked) + `Structure_*.xml`, prepared 2015-04-28. Fetched on **2026-12-03**; same digest in the captures of 2020-06, 2021-02, 2022-01 and 2026-02. | https://www12.statcan.gc.ca/open-gc-ouvert/1996/95F0181XDB96001.ZIP | 2020-06-05 06:30:32 | `dc3c41093a725a2de1bf1cac7a2ba6af636c87c9a23e9ce9170bd20cd1af0543` |
| `98-401-X2016059_eng_CSV.zip` (0.55 MB) | Census Profile, 2016 Census — Canada, provinces and territories (98-401-X2016059; Canada = code 01, provinces/territories = PRUID). Same layout and characteristics as the census-division file. UTF-8 with BOM. | https://www12.statcan.gc.ca/census-recensement/2016/dp-pd/prof/details/download-telecharger/comp/GetFile.cfm?Lang=E&FILETYPE=CSV&GEONO=059 | 2019-06-26 19:26:54 | `e4735a710cfdffdea8b844c06ddf1a85d338ed51d943d31a210718dbd0b2e7c4` |
| `98-316-XWE2011001-101_CSV.zip` (0.09 MB) | Census Profile, 2011 Census — provinces and territories (98-316-XWE2011001, geographic level 101, includes Canada = 01). Latin-1. | http://www12.statcan.gc.ca/census-recensement/2011/dp-pd/prof/details/download-telecharger/comprehensive/comp_download.cfm?LANG=E&CTLG=98-316-XWE2011001&FMT=CSV101 | 2017-10-17 04:11:32 | `ce5cac861ad1a2c8c091f127d991ddd57ec76d3f1be83045c559f02fb5e3c2c2` |
| `99-004-XWE2011001-101_CSV.zip` (0.23 MB) | NHS Profile, 2011 National Household Survey — Canada, provinces and territories (99-004-XWE2011001, level 101), with the list of geographies excluding incompletely enumerated reserves (`-DQ.CSV`). Latin-1; one empty row after Newfoundland and Labrador (skipped). | http://www12.statcan.gc.ca/nhs-enm/2011/dp-pd/prof/details/download-telecharger/comprehensive/comp_download.cfm?LANG=E&CTLG=99-004-XWE2011001&FMT=CSV101 | 2017-07-20 08:09:48 | `4bbc9844cdca7d925e6691f38cf2de628b49cdabe5c40e4cd42a009735a4adbb` |

The three Canada/provinces/territories files (fetched on **2026-12-03**) give the `province` and `country` levels for
2016 and 2011; for 2006, 2001 and 1996 those geographies are read from the SDMX files above, which cover Canada, provinces,
territories, census divisions and census subdivisions. Every level carries the figures StatCan published for it,
never sums of census divisions.

Wayback URL pattern: `https://web.archive.org/web/<capture timestamp>id_/<original URL>`.

## Reference dates
- 2016 Census: 10 May 2016. Sample variables: 25% sample, population in private households.
- 2011 Census: 10 May 2011 (mother tongue, 100% data). **2011 National Household Survey** (voluntary, about one in
  three households, reference date 10 May 2011): ethnic origin, visible minority, religion, citizenship, immigration.
- 2006 Census: 16 May 2006 (20% sample). 2001 Census: 15 May 2001 (20% sample). 1996 Census: 14 May 1996 (20%
  sample; no religion question: religion was asked in 1991 and 2001).

## Licence
Statistics Canada Open Licence (https://www.statcan.gc.ca/en/terms-conditions/open-licence). Cite: Statistics Canada,
2016 Census (98-401-X2016060); 2011 Census (98-316-XWE2011001); 2011 National Household Survey (99-004-XWE2011001);
2006 Census (94-581-XCB2006001); 2001 Census (95F0495XCB2001001); 1996 Census (95F0181XDB96001); 2016 Census, Canada, provinces and territories
(98-401-X2016059); 2011 Census and NHS, provinces and territories (98-316-XWE2011001, 99-004-XWE2011001, level 101).

## Disclosure control
Counts are randomly rounded (multiples of 5); some cells are suppressed (`x`, `F`, `..`, `...`; SDMX `OBS_STATUS`).
NHS small estimates are published as 0. Suppressed cells are never estimated (rule 3).

## Use
Transform: `pipeline/transform_statcan_census_timeline.py` → `data/processed/canada_statcan_census_timeline.parquet`.
The three SDMX zips exceed or approach 50 MB (see `.gitignore`).
