# BNS Moldova — Population and Housing Census 2024 (RPL 2024): migration characteristics (English edition)

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: https://statistica.gov.md/en/final-results-of-the-2024-population-and-housing-census-migration-characteristic-10121_61958.html (final results of the 2024 census, migration characteristics, released 25 Aug 2025).
- **Reference date**: 8 April 2024 (census reference date). Usually resident population of the localities actually
  enumerated: without the administrative-territorial units on the left bank of the Dniester, Bender municipality and
  some localities of Căușeni and Dubăsari districts (footnote 1 of every sheet).
- **Download date**: 2026-11-26
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova".
- **Sheets used** (whole enumerated territory; no breakdown by raion for these variables):
  - **3.1** population by place of birth of persons and parents and by citizenship (rows "Total" and "of the
    total, by citizenship");
  - **3.5** persons born in other countries by country of birth (ten countries + "Alte");
  - **3.8** foreign citizens (stateless persons included) by country of citizenship (nine countries + "Other
    countries"), row "Total".
  Country names as printed in the English edition (several in Romanian, e.g. "Ucraina").
- **File** (versioned, CC BY 4.0):
  - `Anexa_Caracteristici_Migrationale_RPL2024_en.xlsx` — https://statistica.gov.md/files/files/serii_de_timp/recensamant_2024/date_finale/Anexa_Caracteristici_Migra%C8%9Bionale_RPL2024_en.xlsx (71785 bytes, SHA-256 cf5775d4635ebf482df3920ae3e66280bce9d51e1281a311f55e40515f369f75)
- **Transform**: `pipeline/transform_bns_moldova_migration.py` -> `data/processed/moldova_bns_rpl2024_migration.csv`
  (geometry: `data/boundaries/MDADM2024.*`, the enumerated territory at the country level).
