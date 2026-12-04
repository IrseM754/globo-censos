# INS — Population and Housing Census 2011 (RPL 2011), final results: ethnicity, mother tongue, religion, citizenship, place and country of birth (timeline)

- **Publisher**: Institutul National de Statistica (INS, National Institute of Statistics, Romania).
- **Page**: http://www.recensamantromania.ro/rezultate-2/ (final results, published 4-5 July 2013): tables
  8 "Populatia stabila dupa etnie", 10 "... dupa limba materna" and 13 "... dupa religie", each by county,
  municipality, town and commune (stable population).
- **Volume I** ("Populatia stabila (rezidenta) - structura demografica", republished by INS on the same site in
  November 2021): tables 8 "Populatia pe sexe, dupa locul nasterii - judete si categorii de localitati" (place of
  birth by county) and 9 "Populatia pe sexe, dupa tara de nastere si grupa de varsta - categorii de localitati"
  (country of birth, whole country; footnotes: the United Kingdom includes the Channel Islands and the British
  Virgin Islands; the United States include Guam, Puerto Rico, the Virgin Islands and American Samoa; China
  includes Hong Kong and Macao; Israel includes Palestine); table 22 "Populatia pe sexe, dupa cetatenie -
  macroregiuni, regiuni de dezvoltare si judete" (Romanian citizens, foreign citizens by country of citizenship,
  stateless, information not available; same footnotes for China, Israel and the United States).
- **Files** (official URL; how each was obtained in the last run):
  - http://www.recensamantromania.ro/wp-content/uploads/2013/07/sR_Tab_8.xls — Internet Archive capture 20130921053718 (SHA-1 CLGCD2TN35IUYUP7VQZKDX2DWKT7YBQY checked); 1339904 bytes, SHA-256 514554d1afea6941c656567502f765b51d37672f52362102d643dedf0ed13b80
  - http://www.recensamantromania.ro/wp-content/uploads/2013/07/sR_TAB_10.xls — Internet Archive capture 20130929043145 (SHA-1 SX2WYGRGRF5KCRJV44G24YMNSOX3WDES checked); 1309696 bytes, SHA-256 9a40c78d99bf95da8d9da55e70877ce276106246519ea6df28654b9907c56518
  - http://www.recensamantromania.ro/wp-content/uploads/2013/07/sR_TAB_13.xls — Internet Archive capture 20130921053537 (SHA-1 RTKQ7MSRYSGLQ3CACDGYH437QGOBFFKK checked); 1261056 bytes, SHA-256 7a8a6d1cdcd727dab6254e9e2ab9496515a33e50f730276843514653f02b51a3
  - https://www.recensamantromania.ro/wp-content/uploads/2021/11/vol1_t8.xls — Internet Archive capture 20211231233428 (SHA-1 7XL7TKLDNA5KJDJKU66X2BLQN5H2DAAM checked); 163328 bytes, SHA-256 f3a86e24538795293dc1a619c5658a4ceeba6af271e9cc8241b281bee62560ae
  - https://www.recensamantromania.ro/wp-content/uploads/2021/11/vol1_t9.xls — Internet Archive capture 20211231233440 (SHA-1 SPU6V25QJIDN7XRUZNDP62F7QEMN2FGS checked); 141312 bytes, SHA-256 b2e46997f3fa84b1292c84fae454f165b0e5b33cfaef6049d5f9460311c436e4
  - https://www.recensamantromania.ro/wp-content/uploads/2021/11/vol1_t22.xls — Internet Archive capture 20211231233633 (SHA-1 ZXHOXNVYOVOB5BNVY2NZJBM6XMME3GEA checked); 130560 bytes, SHA-256 2e65484a9524e75a80de69ab8348bae96575b58e4c6b22fffc9db195191d9c2e
- **Download date**: 2026-12-04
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
