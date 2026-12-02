# INS — Population and Housing Census 2002 (RPL 2002): ethnicity by county (timeline)

- **Publisher**: Institutul National de Statistica (INS, National Institute of Statistics, Romania).
- **Table**: "1. Populatia dupa etnie la recensamintele din perioada 1930-2011 - judete" (population by ethnicity at
  the 1930, 1956, 1966, 1977, 1992, 2002 and 2011 censuses, by county), table 1 of volume II ("Populatia stabila
  (rezidenta) - structura etnica si confesionala") of the 2011 census final results, as published by INS on
  recensamantromania.ro. Only the 2002 rows are used.
- **Why this table**: the 2002 census publications on insse.ro (`cms/files/RPL2002INS/vol1`, `vol4`, `vol5`: tables
  on ethnicity, mother tongue and religion by county) are scanned page images without a text layer; figures are
  never typed from images or read by OCR in this project, so mother tongue and religion for 2002 are not available.
- **Files** (official URL; how each was obtained in the last run):
  - https://www.recensamantromania.ro/wp-content/uploads/2021/11/vol2_t1.xls — Internet Archive capture 20211231233616 (SHA-1 MZNCTMZFAKHG3W5XDISBIGVF5FDU4SSH checked); 136704 bytes, SHA-256 b5e4c3af3ff25fec0b06b90f80980949ec296fd58485b25fa4f7de6aa1c131fa
- **Download date**: 2026-12-02
- **How**: the INS servers reset every connection from the machine running the pipeline, so the script falls back
  to the Internet Archive capture of the same official URL (raw bytes) and accepts it only if its SHA-1 equals the
  digest the Archive recorded for that URL.
- **Licence**: no reuse licence found; treated as unclear (CLAUDE.md): figures shown citing the source, raw files
  not versioned (regenerate with `pipeline/download_ins_romania_census2002_timeline.py`).
- **Reference date**: 18 March 2002 (census moment; stable population).
- **Layout**: one sheet; for each county (and ROMANIA) a name row followed by one row per census year; columns =
  total and ethnic groups (harmonised over 1930-2011, with footnotes: "Sarbi, Croati, Sloveni" excludes Slovenes
  only in 2011); "-" = zero, "*" = fewer than 3 cases (not shown).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_ins_romania_census2002_timeline.py`.
