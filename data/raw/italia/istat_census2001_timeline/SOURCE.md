# ISTAT — 14° Censimento generale della popolazione e delle abitazioni 2001, variabili censuarie per sezione

- **Page**: «Basi territoriali e variabili censuarie», https://www.istat.it/notizia/basi-territoriali-e-variabili-censuarie/; file https://www.istat.it/storage/cartografia/variabili-censuarie/dati-cpa_2001.zip («Censimento della popolazione e delle
  abitazioni (xls-csv)», 2001): one workbook per region, `dati-cpa_2001/R<nn>_DatiCPA_2001.xls`, sheet
  `R<nn>_DatiCPA` (one row per census section: COD_PRO, COD_COM, PRO_COM, SEZ2001, SEZIONE and the census variables)
  and sheet `Metadati` (names of the variables).
- **Variables used**: ST01 «Stranieri residenti in Italia - Europa», ST02 «… - Africa», ST03 «… - America», ST04
  «Stranieri in Italia - Asia», ST05 «Stranieri in Italia - Oceania», ST06 «Apolidi residenti in Italia», ST07
  «Stranieri residenti in Italia - Totale» (foreign and stateless residents by continent of citizenship).
- **Reference date**: census of 21 October 2001; geography of the 2001 census (municipalities and provinces of 2001).
- **Administrative changes**: ISTAT SITUAS report 129, «Variazioni amministrative e territoriali dei comuni dal 1991»
  (https://situas.istat.it/web/#/home/in-evidenza?id=129&dateFrom=1991-01-01; API `https://situas.istat.it/ShibO2Module/api/Report/Spool/1991-01-01/129`, POST, every row) (`situas_variazioni_comuni.json`, 2356 rows).
- **Download date**: 2026-12-03
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes (https://www.istat.it/note-legali/);
  source: Istat, 14° Censimento generale della popolazione e delle abitazioni 2001, and SITUAS.
  The census archive (~74 MB) is **not versioned** (size); regenerate with
  `pipeline/download_istat_census2001_timeline.py`. The SITUAS list is versioned.
- **Use**: older figures for the timeline (QUESTIONS.md Q84); transform: `pipeline/transform_istat_census2001_timeline.py`.
- **Files**:
  - `dati-cpa_2001.zip` (74237908 bytes, SHA-256 28eea7be2f032b103fc0941ccb26a620abd5a36a46bf8f5b1f43a91ad6eaed19)
  - `situas_variazioni_comuni.json` (1707001 bytes, SHA-256 d0ae840c8001be7dc1f2962bb71c014b8de1903a465c7a66f24f89a097d711ce)
