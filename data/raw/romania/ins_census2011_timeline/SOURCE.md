# INS — Population and Housing Census 2011 (RPL 2011), final results: ethnicity, mother tongue, religion (timeline)

- **Publisher**: Institutul National de Statistica (INS, National Institute of Statistics, Romania).
- **Page**: http://www.recensamantromania.ro/rezultate-2/ (final results, published 4-5 July 2013): tables
  8 "Populatia stabila dupa etnie", 10 "... dupa limba materna" and 13 "... dupa religie", each by county,
  municipality, town and commune (stable population).
- **Files** (official URL; how each was obtained in the last run):
  - http://www.recensamantromania.ro/wp-content/uploads/2013/07/sR_Tab_8.xls — Internet Archive capture 20130921053718 (SHA-1 CLGCD2TN35IUYUP7VQZKDX2DWKT7YBQY checked); 1339904 bytes, SHA-256 514554d1afea6941c656567502f765b51d37672f52362102d643dedf0ed13b80
  - http://www.recensamantromania.ro/wp-content/uploads/2013/07/sR_TAB_10.xls — Internet Archive capture 20130929043145 (SHA-1 SX2WYGRGRF5KCRJV44G24YMNSOX3WDES checked); 1309696 bytes, SHA-256 9a40c78d99bf95da8d9da55e70877ce276106246519ea6df28654b9907c56518
  - http://www.recensamantromania.ro/wp-content/uploads/2013/07/sR_TAB_13.xls — Internet Archive capture 20130921053537 (SHA-1 RTKQ7MSRYSGLQ3CACDGYH437QGOBFFKK checked); 1261056 bytes, SHA-256 7a8a6d1cdcd727dab6254e9e2ab9496515a33e50f730276843514653f02b51a3
- **Download date**: 2026-12-02
- **How**: the INS servers reset every connection from the machine running the pipeline, so the script falls back
  to the Internet Archive capture of the same official URL (raw bytes) and accepts it only if its SHA-1 equals the
  digest the Archive recorded for that URL.
- **Licence**: no reuse licence found; treated as unclear (CLAUDE.md): figures shown citing the source, raw files
  not versioned (regenerate with `pipeline/download_ins_romania_census2011_timeline.py`).
- **Reference date**: 20 October 2011 (census moment; stable population).
- **Layout**: one sheet per table; rows named (ROMANIA, county, "A. MUNICIPII SI ORASE" / "B. COMUNE" and their
  units), columns = total and categories; "-" = zero, "*" = confidential.
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_ins_romania_census2011_timeline.py`.
