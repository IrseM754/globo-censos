# MONSTAT — 2011 Census of Population, Households and Dwellings: ethnicity, mother tongue, religion, citizenship by municipality (timeline)

- **Publisher**: Statistical Office of Montenegro (MONSTAT).
- **Page**: https://www.monstat.org/eng/page.php?id=394 ("Census 2011 data - Municipalities"; tables in Excel, bilingual Montenegrin / English).
- **Download date**: 2026-12-02
- **Raw files not versioned** (no clear reuse licence; QUESTIONS.md Q14 = B): regenerate with
  `pipeline/download_monstat_montenegro_census2011_timeline.py`. Only aggregated figures are shown, citing MONSTAT.
- **Licence**: no reuse licence stated (as for the 2023 census). Source cited as: Statistical Office of Montenegro
  (MONSTAT), Census 2011.
- **Reference date**: 1 April 2011, 00:00 (census moment).
- **Files** (saved as published):
  - `O17_ethnicity.xls` — Table O17. Population by ethnicity per municipalities; https://www.monstat.org/userfiles/file/popis2011/PODACI%20OPSTINE/tabela%20O17.xls (34816 bytes, SHA-256 4ae058f295c35096267f15852e76846dd9c628fe8d915a40916b0aba81f3a30f)
  - `O18_mother_tongue.xls` — Table O18. Population by mother tongue per municipalities; https://www.monstat.org/userfiles/file/popis2011/PODACI%20OPSTINE/tabela%20O18.xls (34304 bytes, SHA-256 5071b3e38c61edc3494c86cd7e5f42ea2884afc85a1d2ee690da4dfe3a66ff78)
  - `O19_religion.xls` — Table O19. Population by religion, per municipalities; https://www.monstat.org/userfiles/file/popis2011/PODACI%20OPSTINE/tabela%20O19.xls (32256 bytes, SHA-256 6642388bc1f17313cb50c7e9f9552de14073a854df5adc33c335c7f09084a913)
  - `O10_citizenship.xls` — Table O10. Population of Montenegro by citizenship and by municipality; https://www.monstat.org/userfiles/file/popis2011/PODACI%20OPSTINE/tabela%20O10.xls (30720 bytes, SHA-256 1d2c07dcaf7188df9136fc8904edf1219ece7ed308eb67be63d344a24b52608d)
- **Use**: older figures for the timeline (QUESTIONS.md Q84); only the row "Crna Gora / Montenegro" is used, as for
  2023. Transform: `pipeline/transform_monstat_montenegro_census2011_timeline.py`.
