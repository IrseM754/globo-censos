# INS — Population and Housing Census 2021 (RPL 2021), final results: ethnicity, mother tongue, religion

- **Publisher**: Institutul National de Statistica (INS, National Institute of Statistics, Romania).
- **Page**: https://www.recensamantromania.ro/rezultate-rpl-2021/rezultate-definitive/ ("Rezultate definitive"), tables
  2.2 "Populatia rezidenta dupa etnie", 2.3 "... dupa limba materna", 2.4 "... dupa religie"
  (macroregions, development regions, counties, municipalities, towns and communes) and
  1.6 "Populatia rezidenta dupa locul nasterii" (sheet 1.6.2: counties, municipalities, towns and communes;
  born in the census locality / another locality of the census county (urban, rural) / another county
  (urban, rural) / another country (EU, non-EU)).
- **Files** (official URL; how each was obtained in the last run):
  - `Tabel-2.02.1-si-Tabel-2.02.2.xlsx` <https://www.recensamantromania.ro/wp-content/uploads/2023/06/Tabel-2.02.1-si-Tabel-2.02.2.xlsx> (408035 bytes, SHA-256 82268e5c7b796b8b787f5c95b89d719c0c0079f31ff5008d83e4fab94fd466e1); Internet Archive capture https://web.archive.org/web/20260702143447id_/https://www.recensamantromania.ro/wp-content/uploads/2023/06/Tabel-2.02.1-si-Tabel-2.02.2.xlsx (SHA-1 GOKKWVK4RWKAZ7DQ3O4I6J5L4O74NFE3 = Archive digest of the official URL)
  - `Tabel-2.03.1-si-Tabel-2.03.2.xlsx` <https://www.recensamantromania.ro/wp-content/uploads/2023/06/Tabel-2.03.1-si-Tabel-2.03.2.xlsx> (407822 bytes, SHA-256 6486a080aea432987ca02e5cc90413fadbaae1328e4e901dc10f741897a09917); Internet Archive capture https://web.archive.org/web/20260719115919id_/https://www.recensamantromania.ro/wp-content/uploads/2023/06/Tabel-2.03.1-si-Tabel-2.03.2.xlsx (SHA-1 MUIRB4YHH52VITFC76EOYB6BOGDZJWES = Archive digest of the official URL)
  - `Tabel-2.04.1-si-Tabel-2.04.2.xlsx` <https://www.recensamantromania.ro/wp-content/uploads/2023/06/Tabel-2.04.1-si-Tabel-2.04.2.xlsx> (463240 bytes, SHA-256 7fc33e875450209b255ab6d868209d96ca918cbb92fef66800f5e227ee6f5c31); Internet Archive capture https://web.archive.org/web/20260719115919id_/https://www.recensamantromania.ro/wp-content/uploads/2023/06/Tabel-2.04.1-si-Tabel-2.04.2.xlsx (SHA-1 GSDWBVOLP2N6FYDMPD7V5LEPL424MKJK = Archive digest of the official URL)
  - `1.06_1.06.1-si-1.06.2.xls` <https://www.recensamantromania.ro/wp-content/uploads/2023/06/1.06_1.06.1-si-1.06.2.xls> (516096 bytes, SHA-256 b359b2732abf6259afaf9da0c39e82502f8a67c4977d71102401486da6079d45); Internet Archive capture https://web.archive.org/web/20250406120934id_/https://www.recensamantromania.ro/wp-content/uploads/2023/06/1.06_1.06.1-si-1.06.2.xls (SHA-1 QTKOJNOYNOPD3BALMCFT4BO4AWCLBR5T = Archive digest of the official URL)
- **Download date**: 2026-11-19
- **How**: the INS servers reset every connection from the machine running the pipeline (2026-11-19), so the
  script falls back to the Internet Archive capture of the same official URL (raw bytes) and accepts it only
  if its SHA-1 equals the content digest recorded by the Archive for that URL in all captures since 2023
  (the same file the INS has served unchanged since June 2023).
- **Licence**: no reuse licence found (the INS site could not be read). Treated as unclear (CLAUDE.md): data
  shown citing the source ("Sursa: INS, Recensamantul populatiei si locuintelor din anul 2021, date
  definitive"), raw workbooks **not versioned**, permission request listed for Phase 7.
- **Reference date**: 1 December 2021 (resident population).
- **Layout** (tables 2.x): sheet x.1 = ROMANIA, MACROREGIUNEA 1-4 (NUTS1, not used), development regions (NUTS2) and counties
  (judete, NUTS3), by name; sheet x.2 = counties and their municipalities/towns/communes (UAT = LAU), by name
  (no codes). "-" = zero, "*" = confidential value (`valoare confidentiala`). Categories in Romanian only.
  Table 1.6 (.xls): sheet 1.6.2 has ROMANIA, county and municipality rows by name, without indentation.
- Transform: `pipeline/transform_ins_romania.py`.
- **Methodology note ("Informatie nedisponibila")**: the national metadata file that INS sent to Eurostat for the
  2021 census, <https://ec.europa.eu/eurostat/cache/metadata/EN/cens_21_esmscs21_ro.htm> (metadata last certified
  16 May 2025, posted 19 May 2025; read 2026-11-28), section 18.5 "Data compilation": non-enumerated persons were
  added from administrative sources ("indirect data collection"), and because those sources do not hold them,
  the answer "Not available" is left for ethnic group, mother tongue and religion (among other variables).
  This explains the published category; it is only cited in the source note (`note.ins2021`), no figure is taken from it.
