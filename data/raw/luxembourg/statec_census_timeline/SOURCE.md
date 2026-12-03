# STATEC Luxembourg — population by citizenship and by country of birth at the censuses 2001 and 2011

- **Publisher**: STATEC (Institut national de la statistique et des études économiques du Grand-Duché de
  Luxembourg), LUSTAT database (.Stat Suite), census data ("Author: STATEC, Census data").
- **Dataflows** (SDMX 2.1 REST, agency LU1):
  - `DSD_CENSUS_HIST@DF_B1753` — "Population change by citizenship 1875 - 2021" ("Evolution de la population par
    nationalité"), https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]=DSD_CENSUS_HIST%40DF_B1753&df[ag]=LU1
  - `DSD_CENSUS_HIST@DF_B1754` — "Population change by country of birth 1880 - 2021" ("Evolution de la population par pays
    de naissance"), https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]=DSD_CENSUS_HIST%40DF_B1754&df[ag]=LU1
- **API requests**:
  - `DF_B1753.csv`: https://lustat.statec.lu/rest/data/LU1,DSD_CENSUS_HIST@DF_B1753,/all (Accept: `application/vnd.sdmx.data+csv;version=1.0.0`)
  - `DF_B1754.csv`: https://lustat.statec.lu/rest/data/LU1,DSD_CENSUS_HIST@DF_B1754,/all (Accept: `application/vnd.sdmx.data+csv;version=1.0.0`)
  - `DSD_CENSUS_HIST.structure.xml`: https://lustat.statec.lu/rest/dataflow/LU1/DSD_CENSUS_HIST@DF_B1753/latest?references=all
- **Selection**: everything (all codes, all census years); the transform uses the censuses of 1991, 2001 and 2011 only
  (the 2021 census and the newer register figures are other sources).
- **Reference dates**: census of 1 March 1991 (first step of the timeline, QUESTIONS.md Q125); census of
  15 February 2001; census of 1 February 2011 (population of usual residence).
- **Geography**: Luxembourg as a whole (the dataflows have no regional dimension).
- **Download date**: 2026-12-03
- **Licence**: Creative Commons CC0 1.0 (STATEC portal legal notice, https://statistiques.public.lu/en/support/notice.html:
  published "without restriction, under the terms of the Universal Transfer in the Public Domain Creative Commons
  CC0 1.0"; STATEC asks reusers to cite it as the source). Raw files versioned.
- **Files** (SHA-256):
  - `DF_B1753.csv` (14175 bytes) `3904fcd278cc3ad5998fe6de61fb08336e9e5a3b5fcbf3d2c6c352a6784b83ed`
  - `DF_B1754.csv` (10565 bytes) `660d3611335273857f4d6cba80daa6743917b99666b46d078270fbf7ccfc3d79`
  - `DSD_CENSUS_HIST.structure.xml` (994397 bytes) `8512153e1c998256b23dc66083b65e1a9c32b418e97e3fa6c0253f1c226955dc`
- **Use**: older census figures for the timeline (QUESTIONS.md Q84); transform:
  `pipeline/transform_statec_census_timeline.py`.
