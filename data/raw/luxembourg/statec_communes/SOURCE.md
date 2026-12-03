# STATEC Luxembourg — 2021 census: population by commune and citizenship / country of birth

- **Publisher**: STATEC (Institut national de la statistique et des études économiques du Grand-Duché de
  Luxembourg), LUSTAT database (.Stat Suite), census data ("Author: STATEC, Census data", published 18/12/2024).
- **Dataflows** (SDMX 2.1 REST, agency LU1, version 1.0):
  - `DSD_CENSUS_GROUP7_10@DF_B1625` — "Population by canton and municipality, citizenship and sex"
    ("Population par canton et commune selon la nationalité et le sexe"),
    https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]=DSD_CENSUS_GROUP7_10%40DF_B1625&df[ag]=LU1
  - `DSD_CENSUS_GROUP7_10@DF_B1626` — "Population by canton and municipality, country of birth and sex"
    ("Population par canton et commune selon le pays de naissance et le sexe"),
    https://lustat.statec.lu/vis?df[ds]=ds-release&df[id]=DSD_CENSUS_GROUP7_10%40DF_B1626&df[ag]=LU1
- **API requests**:
  - `DF_B1625.csv`: https://lustat.statec.lu/rest/data/LU1,DSD_CENSUS_GROUP7_10@DF_B1625,1.0/all (Accept: `application/vnd.sdmx.data+csv;version=1.0.0`)
  - `DF_B1626.csv`: https://lustat.statec.lu/rest/data/LU1,DSD_CENSUS_GROUP7_10@DF_B1626,1.0/all (Accept: `application/vnd.sdmx.data+csv;version=1.0.0`)
  - `CL_CANTON_MUNICIPALITY.xml`: https://lustat.statec.lu/rest/codelist/LU1/CL_CANTON_MUNICIPALITY/latest
  - `CL_CITIZEN.xml`: https://lustat.statec.lu/rest/codelist/LU1/CL_CITIZEN/latest
  - `CL_POB.xml`: https://lustat.statec.lu/rest/codelist/LU1/CL_POB/latest
- **Selection**: everything (all sexes, the country, the 12 cantons and the 102 communes of the census date).
- **Reference date**: census of 8 November 2021 (population of usual residence; STATEC,
  https://statistiques.public.lu/en/recensement/histoire-et-apercu.html, and the grand-ducal regulation of
  30 July 2021 prescribing the census "au 8 novembre 2021").
- **Categories published by commune**: citizenship — Luxembourg, Foreign (EU-27), Foreign (non EU-27), Stateless,
  Not stated; country of birth — Luxembourg, Other EU-27 Member State, Foreign (non EU-27), Other, Not stated.
  STATEC publishes no finer breakdown by commune.
- **Download date**: 2026-12-03
- **Licence**: Creative Commons CC0 1.0 (STATEC portal legal notice, https://statistiques.public.lu/en/support/notice.html:
  published "without restriction, under the terms of the Universal Transfer in the Public Domain Creative Commons
  CC0 1.0"; STATEC asks reusers to cite it as the source). Raw files versioned.
- **Files** (SHA-256):
  - `DF_B1625.csv` (314845 bytes) `c4f6a83e563d12b0d8b62b0b4dffcdfed6285ed24587d20057732100bbde1b94`
  - `DF_B1626.csv` (314605 bytes) `a7f0f88c5b2c05a7800b3c441bdd361a2ff998e55037c9e09540daff7f2893a0`
  - `CL_CANTON_MUNICIPALITY.xml` (39418 bytes) `0f0d5de22cadeb30d1626f44458ad3400a1c17e2517b067b150ad7f7016df1b8`
  - `CL_CITIZEN.xml` (43612 bytes) `fae47b4d0034e50e937e3d50b64c19c6db522d3982154379edaae4775b816eb1`
  - `CL_POB.xml` (67864 bytes) `e7a27f0104c020d4b2fa74d925daf9846c63f6dd2bb7558079744f3755bebc15`
- **Transform**: `pipeline/transform_statec_communes.py`.
