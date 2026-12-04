# BNS Moldova — Population and Housing Census 2014: ethnicity, languages and religion by raion

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: https://statistica.gov.md/en/census-of-population-and-housing-2014-122.html ("Results" of the 2014 census).
- **Reference date**: 12 May 2014 (census day). Enumerated population, without the eastern raioane (Left Bank
  of the Dniester) and Bender municipality, which the census did not cover (BNS footnote to table 1).
- **Download date**: 2026-11-23
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova"; the map shows derived counts (see
  below), which is stated as a modification.
- **Tables used**:
  - `Caracteristici_populatie_RPL_2014_rom_rus_eng.xls`, sheets **12** (ethnic structure), **13** (mother tongue)
    and **14** (language usually used for communication), "in territorial aspect": per raion/municipality the
    population that declared the item and its structure **in %** (8 published groups: the 7 largest and
    "other"). The percentages are stored in the workbook at full double precision, so
    `% x declared / 100` gives back the exact whole counts (every value is within 1e-9 of an integer and the
    counts add up exactly to the declared population; checked by the transform, which fails otherwise). A dash
    ("-") is a zero cell. The population that did not declare the item is the enumerated total of sheet 2.1
    minus the declared population of the sheet (both published counts).
  - `Caracteristici_populatie_Comune_RPL_2014_rom_rus_eng.xls`, sheet **2.1** (population by religion, in
    territorial aspect): counts of the enumerated population, 14 religious groups and the population that did
    not declare a religion, for the 35 units (Chisinau, Balti, 32 raioane, ATU Gagauzia).
  - same workbook, sheet **3** (persons by citizenship, age group, sex and areas), whole country only: citizens
    of Moldova, citizens of other countries, without citizenship (all ages, total population).
- **Files** (versioned, CC BY 4.0):
  - `Caracteristici_populatie_RPL_2014_rom_rus_eng.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamint_pop_2014/Rezultate/Tabele/Caracteristici_populatie_RPL_2014_rom_rus_eng.xls (243200 bytes, SHA-256 57cc3aaea87167b3387d1121c2e38ce8763e3ed7b294f1be0828361ebdb93cdc)
  - `Caracteristici_populatie_Comune_RPL_2014_rom_rus_eng.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamint_pop_2014/Rezultate/Tabele/Caracteristici_populatie_Comune_RPL_2014_rom_rus_eng.xls (191488 bytes, SHA-256 c69138b33cd4f4a550e8f8c686c4c7e60d2560b62239518f9b17ef4ffa7cbd4b)
- **Transform**: `pipeline/transform_bns_moldova_census2014_timeline.py` -> `data/processed/moldova_bns_census2014_timeline.csv`
  (geometry: `data/boundaries/MDRAI2020.*`, geoBoundaries MDA ADM1).
