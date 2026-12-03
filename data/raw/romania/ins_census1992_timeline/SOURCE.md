# INS — Population and Housing Census 1992: ethnicity by county (timeline)

- **Publisher**: Institutul National de Statistica (INS, National Institute of Statistics, Romania).
- **Table**: "1. Populatia dupa etnie la recensamintele din perioada 1930-2011 - judete" (population by ethnicity at
  the 1930, 1956, 1966, 1977, 1992, 2002 and 2011 censuses, by county), table 1 of volume II of the 2011 census final
  results, as published by INS on recensamantromania.ro. Only the 1992 rows are used here.
- **File**: no file of its own. This source reads the workbook already downloaded for the 2002 rows,
  `data/raw/romania/ins_census2002_timeline/vol2_t1.xls` (official URL
  https://www.recensamantromania.ro/wp-content/uploads/2021/11/vol2_t1.xls; SHA-256
  b5e4c3af3ff25fec0b06b90f80980949ec296fd58485b25fa4f7de6aa1c131fa). See
  `data/raw/romania/ins_census2002_timeline/SOURCE.md` for how it is obtained (Internet Archive capture
  20211231233616 of the official URL, digest checked) and regenerate it with
  `pipeline/download_ins_romania_census2002_timeline.py`.
- **Download date**: 2026-12-02 (the workbook); 1992 rows first read on 2026-12-03.
- **Licence**: no reuse licence found; treated as unclear (CLAUDE.md): figures shown citing the source, the raw
  workbook is not versioned.
- **Reference date**: 7 January 1992 (census moment).
- **Coverage**: ROMANIA and the 41 counties plus the Municipality of Bucharest, in the present county structure
  (Ilfov has its own 1992 row). "-" = zero, "*" = fewer than 3 cases (not shown): the published total minus the
  published groups is kept as "Not published (confidential)". NUTS 2 regions are not published and are not summed.
- **Not available**: mother tongue and religion at the 1992 census. The 1992 census volumes are not online in a
  machine-readable form; the other tables of volume II could not be inspected (the INS servers reset every
  connection from the machine running the pipeline and the Internet Archive was offline on 2026-12-03).
- **Use**: what Romania shows at the first position of the timeline (year 2000; QUESTIONS.md Q125). Transform:
  `pipeline/transform_ins_romania_census1992_timeline.py`.
