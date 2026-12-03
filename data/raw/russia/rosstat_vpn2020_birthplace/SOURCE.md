# Rosstat — All-Russian Population Census 2020 (VPN-2020, October 2021): population by place of birth

- **Publisher**: Federal State Statistics Service (Rosstat, Федеральная служба государственной статистики).
- **Page**: Volume 6 «Миграция населения» <https://rosstat.gov.ru/vpn/2020/Tom6_Migraciya_naseleniya> (final results, file dated 31.12.2022).
- **Files** (Excel workbook, Russian; official URL and how it was obtained in the last run):
  - `Tom6_tab1_VPN-2020.xlsx` <https://rosstat.gov.ru/storage/mediabank/Tom6_tab1_VPN-2020.xlsx> (128035 bytes, SHA-256 4a95d88c4e501cf2dc0977333e3ac33308482c35c213ad7b42c5b8f9891d218d); Internet Archive capture https://web.archive.org/web/20260303012704id_/https://rosstat.gov.ru/storage/mediabank/Tom6_tab1_VPN-2020.xlsx (SHA-1 ZSVV7K5HY3FVW7JIKJE7P4Z3MQROJ67N = Archive digest of the official URL)
- **Table used**: Table 1 «Население по месту рождения и месту проживания на территории Российской Федерации по
  субъектам Российской Федерации» (one sheet «таб. 1»). Columns: «Всего» and every federal district / federal
  subject of residence. Rows: «Все население» (total) = «Российская Федерация» (born in Russia; broken down into
  federal districts and subjects of birth, plus «Субъект Российской Федерации не указан») + «Зарубежные страны»
  (born abroad; broken down into 45 named countries and «другие страны мира») + «Территория не указана»
  (territory of birth not stated). Both sums are checked by the transform for every subject read.
- **Download date**: 2026-12-03
- **How**: rosstat.gov.ru resets the connection or presents a certificate from a Russian CA that the machine
  running the pipeline does not trust (TLS verification is never skipped), so the script falls back to the
  Internet Archive capture of the same official URL (raw bytes) and accepts it only if its SHA-1 equals the
  content digest recorded by the Archive for that URL in all its captures from November 2022 to March 2026.
- **Licence**: not stated (the volume pages only carry «© 1999—2026 Copyright Федеральная служба государственной
  статистики»). As for the other Rosstat files (CLAUDE.md, sources without a clear licence), the figures are shown
  citing "Rosstat, All-Russian Population Census 2020" and the workbook is **not versioned** (regenerate with
  `pipeline/download_rosstat_vpn2020_birthplace.py`); asking Rosstat for permission is left for Phase 7.
- **Reference date**: 1 October 2021 (census held 15 October – 14 November 2021, reference 00:00 on 1 October
  2021; called "2020" after its original, postponed date); permanent population.
- **Notes**: the methodological explanations are in `Tom6_met_VPN-2020.pdf` on the Volume 6 page (not downloaded).
  Rosstat counts births in the Republic of Crimea and Sevastopol under «Российская Федерация» (rows of the
  Southern Federal District) and lists «Абхазия» and «Южная Осетия» among the foreign countries; both are kept
  as published (the map shows the categories exactly as Rosstat prints them).
- Transform: `pipeline/transform_rosstat_vpn2020_birthplace.py`.
