# Rosstat — All-Russian Population Census 2020 (VPN-2020, October 2021): nationality, mother tongue, citizenship

- **Publisher**: Federal State Statistics Service (Rosstat, Федеральная служба государственной статистики).
- **Pages**: Volume 5 «Национальный состав и владение языками» <https://rosstat.gov.ru/vpn/2020/Tom5_Nacionalnyj_sostav_i_vladenie_yazykami>; Volume 4 «Гражданство» <https://rosstat.gov.ru/vpn/2020/Tom4_Grazhdanstvo>
  (final results, files dated 31.12.2022).
- **Files** (Excel workbooks, Russian; official URL and how each was obtained in the last run):
  - `Tom5_tab1_VPN-2020.xlsx` <https://rosstat.gov.ru/storage/mediabank/Tom5_tab1_VPN-2020.xlsx> (page https://rosstat.gov.ru/vpn/2020/Tom5_Nacionalnyj_sostav_i_vladenie_yazykami; 1610049 bytes, SHA-256 d4ada3910e33fc2322c5e8ab9fabc39c078841f043616bd6bbebd6964b28d6e1); Internet Archive capture https://web.archive.org/web/20261010081448id_/https://rosstat.gov.ru/storage/mediabank/Tom5_tab1_VPN-2020.xlsx (SHA-1 OUB33VHEZFPAHQSGZRT2F4PXR34Z3IOX = Archive digest of the official URL)
  - `Tom5_tab6_VPN-2020.xlsx` <https://rosstat.gov.ru/storage/mediabank/Tom5_tab6_VPN-2020.xlsx> (page https://rosstat.gov.ru/vpn/2020/Tom5_Nacionalnyj_sostav_i_vladenie_yazykami; 978908 bytes, SHA-256 619ee91c4d128cfe0f56713a2ec384ea6d31eb88a3555a8875358aceb3bd3ebf); Internet Archive capture https://web.archive.org/web/20261031152210id_/https://rosstat.gov.ru/storage/mediabank/Tom5_tab6_VPN-2020.xlsx (SHA-1 UZP7OYPURVFNSZSXWX4U2HKFNDZP4QV2 = Archive digest of the official URL)
  - `Tom4_tab2_VPN-2020.xlsx` <https://rosstat.gov.ru/storage/mediabank/Tom4_tab2_VPN-2020.xlsx> (page https://rosstat.gov.ru/vpn/2020/Tom4_Grazhdanstvo; 953005 bytes, SHA-256 dbe1d1bb5631126ecb85794490dc58c98d21ab49fd6630434fb4e70f219058dc); Internet Archive capture https://web.archive.org/web/20260219171913id_/https://rosstat.gov.ru/storage/mediabank/Tom4_tab2_VPN-2020.xlsx (SHA-1 2EQ35AFWLX6ZYBUA7ZYIG3KLX6NHUOWL = Archive digest of the official URL)
- **Tables used**:
  - `Tom5_tab1_VPN-2020.xlsx` — Table 1 «Национальный состав населения»: one sheet per federal subject; column
    «Городское и сельское население / мужчины и женщины» (all population, both sexes). Rows: «Все население»
    (total), «Указавшие национальную принадлежность» (stated a nationality) broken down into every nationality
    (indent level 1; the sub-groups at indent level 2 are counted inside the nationality above them),
    «Указавшие другие ответы о национальной принадлежности», «Нет национальной принадлежности», and «Лица, в
    переписных листах которых национальная принадлежность не указана» (not stated).
  - `Tom5_tab6_VPN-2020.xlsx` — Table 6 «Население по родному языку»: one sheet per federal subject; column
    «Городское и сельское население». Rows: «Указавшие родной язык» (stated a mother tongue) and every language.
  - `Tom4_tab2_VPN-2020.xlsx` — Table 2 «Население по гражданству и возрастным группам по субъектам Российской
    Федерации» (citizenship): one sheet with a block per subject; column «Всего» (all ages). Rows: «Указавшие
    гражданство» (граждане России, иностранные граждане by country, Без гражданства) and «Не указавшие гражданство».
- **Download date**: 2026-12-02
- **How**: rosstat.gov.ru resets the connection or presents a certificate from a Russian CA that the machine
  running the pipeline does not trust (2026-11-23; TLS verification is never skipped), so the script falls back
  to the Internet Archive capture of the same official URL (raw bytes) and accepts it only if its SHA-1 equals
  the content digest recorded by the Archive for that URL in all its captures from September 2023 to 2026 (the
  same file Rosstat has served unchanged since then).
- **Licence**: not stated. The volume pages (archived copy of 29 Oct 2026) only carry «© 1999—2026 Copyright
  Федеральная служба государственной статистики»; no terms-of-use page could be reached. As for the other
  sources without a clear licence (CLAUDE.md), the figures are shown citing "Rosstat, All-Russian Population
  Census 2020" and the workbooks are not versioned (regenerate with `pipeline/download_rosstat_vpn2020.py`);
  asking Rosstat for permission is left for Phase 7.
- **Reference date**: 1 October 2021 (the census was held from 15 October to 14 November 2021, with reference
  to 00:00 on 1 October 2021; it is called "2020" after its original, postponed date); permanent population.
- **Notes**: the methodological explanations are in `Tom5_met_VPN-2020.pdf` on the Volume 5 page (not downloaded).
  Table 1 publishes 16,594,759 people whose census form
  has no nationality (of whom 7,004,052 refused to answer the question) as their own row; they are kept as a
  category, never redistributed.
- Transform: `pipeline/transform_rosstat_vpn2020.py`.
