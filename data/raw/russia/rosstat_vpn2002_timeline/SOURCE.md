# Rosstat — All-Russian Population Census 2002 (VPN-2002): nationality, citizenship (timeline)

- **Publisher**: Federal State Statistics Service (Rosstat; in 2002–2004 Госкомстат России), on the official census
  site <http://www.perepis2002.ru/>.
- **Publication**: «Итоги Всероссийской переписи населения 2002 года», Volume 4 «Национальный состав и владение
  языками, гражданство» (final results, published 2004–2005), tables as Excel workbooks under
  <http://www.perepis2002.ru/ct/doc/>.
- **Files** (Excel 97–2003 workbooks, Russian; official URL, archive URL and how each was obtained in the last run):
  - `TOM_04_01.xls` — Volume 4, Table 1 «Национальный состав населения» (Russia; used only to check the sum of the subjects against the published national total). Official URL <http://www.perepis2002.ru/ct/doc/TOM_04_01.xls>; archive URL <https://web.archive.org/web/20060331190459id_/http://www.perepis2002.ru:80/ct/doc/TOM_04_01.xls>; 52224 bytes, SHA-256 508210d0d6f47b0c92766e86845bba46b3a22eae9df0a48a41573b72c8399803; obtained from the Internet Archive capture https://web.archive.org/web/20060331190459id_/http://www.perepis2002.ru:80/ct/doc/TOM_04_01.xls (SHA-1 QI5YL7KFAG5Q6EEZOZ2EXA7GVHE4T474 = Archive digest of the official URL)
  - `TOM_04_03.xls` — Volume 4, Table 3 «Население по национальности и владению русским языком по субъектам Российской Федерации». Official URL <http://www.perepis2002.ru/ct/doc/TOM_04_03.xls>; archive URL <https://web.archive.org/web/20060331190513id_/http://www.perepis2002.ru:80/ct/doc/TOM_04_03.xls>; 884224 bytes, SHA-256 81f43fab558c42da48f45ca721ee0630ac2e9fe44f4482225ac487d121255354; obtained from the Internet Archive capture https://web.archive.org/web/20060331190513id_/http://www.perepis2002.ru:80/ct/doc/TOM_04_03.xls (SHA-1 MVSHEP3UU73W5OC3R36D3AFMGMHSRL5I = Archive digest of the official URL)
  - `TOM_04_2_08.xls` — Volume 4, Table 15 «Население по гражданству и возрастным группам по субъектам Российской Федерации». Official URL <http://www.perepis2002.ru/ct/doc/TOM_04_2_08.xls>; archive URL <https://web.archive.org/web/20060108114011id_/http://www.perepis2002.ru:80/ct/doc/TOM_04_2_08.xls>; 461312 bytes, SHA-256 d3ac69359d2268da27f3087b6fc50eb3cbced0a642dd5c97b2b75d763ddb8ed6; obtained from the Internet Archive capture https://web.archive.org/web/20060108114011id_/http://www.perepis2002.ru:80/ct/doc/TOM_04_2_08.xls (SHA-1 6JYKZVW3VZAX6IM7SPEV5I346WMOU7MZ = Archive digest of the official URL)
- **Tables used**:
  - Table 1 «Национальный состав населения» — only the national total, to check that the subjects of Table 3 add
    up to it.
  - Table 3 «Население по национальности и владению русским языком по субъектам Российской Федерации» — column
    «Численность лиц соответствующей национальности» (the column «из них владеют русским языком» is not used).
    Per subject: total, every nationality (sub-groups, indented one level deeper, are counted inside the
    nationality above them), «Лица других национальностей (не перечисленных выше)» and «Лица, не указавшие
    национальность в переписном листе».
  - Table 15 «Население по гражданству и возрастным группам по субъектам Российской Федерации» — column «Всего»
    (all ages). Per subject: граждане России (dual citizens included), иностранные граждане (стран СНГ by
    country; других стран мира with a selection of countries listed), без гражданства, гражданство не указано.
- **Not used**: the 2002 census asked which languages a person speaks (multiple answers), not a mother tongue; the
  proficiency counts overlap and do not partition the population, so there is no language variable for 2002.
- **Download date**: 2026-12-03
- **How**: the domain perepis2002.ru expired in 2026 (registrar parking page) and rosstat.gov.ru does not serve
  the 2002 tables, so the script takes the Internet Archive capture of the official URL (raw bytes) and accepts
  any copy only if its SHA-1 equals the content digest recorded by the Archive for that URL (the same digest in
  every capture from 2006 to 2026).
- **Licence**: not stated (the census site only carries the Goskomstat/Rosstat copyright notice; no terms of use).
  As for the 2010 and 2020 censuses and the other sources without a clear licence (CLAUDE.md), the figures are
  shown citing "Rosstat, All-Russian Population Census 2002" and the raw files are not versioned (regenerate with
  `pipeline/download_rosstat_russia_vpn2002_timeline.py`); asking Rosstat for permission is left for Phase 7.
- **Reference date**: 9 October 2002, 00:00 (the census was held from 9 to 16 October 2002); permanent population.
- Transform: `pipeline/transform_rosstat_russia_vpn2002_timeline.py`.
