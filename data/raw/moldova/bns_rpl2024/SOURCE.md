# BNS Moldova — Population and Housing Census 2024 (RPL 2024): ethno-cultural characteristics

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: https://statistica.gov.md/ro/rezultatele-finale-ale-recensamantului-populatiei-si-locuintelor-2024-caracteris-10121_62043.html (final results of the 2024 census, ethno-cultural characteristics, released 20 Oct 2025;
  Romanian only — there is no English edition of the annex).
- **Reference date**: 2024 census (the sheets of the annex give no exact reference date; the map labels it
  "census 2024"). Usually resident population of the territory covered by the census, without the eastern
  raioane (Left Bank of the Dniester) and Bender municipality (see the footnotes of each sheet).
- **Download date**: 2026-11-25
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova".
- **Sheets used** (counts by municipality / raion / ATU Gagauzia, with the CUATM code; rows of the development
  regions Nord, Centru, Sud and UTAG are subtotals and are skipped):
  - **5.4** population by ethnicity ("etnia declarată" + "nu au declarat etnia");
  - **5.13** population by mother tongue;
  - **5.20** population by the language usually spoken;
  - **5.29** population by religion.
  The BNS adds in the language sheets an analytical column that adds up "moldovenească" and "română"; it is not
  used (it would count the same people twice; rule 3).
- **File** (versioned, CC BY 4.0):
  - `Anexa_Caracteristici_Etnoculturale_RPL2024.xlsx` — https://statistica.gov.md/files/files/ComPresa/Recensamant/2024/Ro/Anexa_Caracteristici_Etnoculturale_RPL2024.xlsx (1310944 bytes, SHA-256 a84bac831db56553107f4721b21e0085e7db81cc97757b364fd68857c8b28a4f)
- **Transform**: `pipeline/transform_bns_moldova_rpl2024.py` -> `data/processed/moldova_bns_rpl2024.csv`
  (geometry: `data/boundaries/MDRAI2020.*`, geoBoundaries MDA ADM1).
