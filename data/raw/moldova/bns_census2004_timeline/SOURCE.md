# BNS Moldova — Population Census 2004: nationality and religion by raion

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: https://statistica.gov.md/ro/caracteristici-demografice-nationale-lingvistice-culturale-52_3669.html ("Recensamantul populatiei 2004" > "Caracteristici demografice, nationale, lingvistice,
  culturale"; same files linked from the English page
  https://statistica.gov.md/en/demographic-national-language-and-cultural-characteristics-52_3670.html).
- **Reference year**: 2004 (Population Census 2004; the census day is not stated on the results page). Population without the eastern raioane (Left Bank
  of the Dniester) and Bender municipality (footnote "*) Fara raioanele de Est si mun. Bender" of table 7). Table 7
  also lists localities of Causeni raion (Chitcani, Meresenii, Zahorna, Cremenciug, Gisca) and of Dubasari raion
  (Roghi) where the census was not carried out (de facto under Transnistrian jurisdiction); the raion figures
  are those published, without these villages.
- **Download date**: 2026-12-03
- **Licence**: BNS terms of use — Creative Commons Attribution 4.0 International (CC BY 4.0)
  (https://statistica.gov.md/en/terms-of-use-of-data-national-bureau-of-statistics-139_4417.html).
  Cite as "Source: National Bureau of Statistics of the Republic of Moldova".
- **Tables used**:
  - `7_Populatia_pe_nation_localit_ro.xls` — "Population by nationalities and localities, in territorial aspect":
    counts by raion/municipality (rows "Raionul ...", "Municipiu(l) ...", "UTA Gagauzia"; locality rows are not
    used) for 9 nationalities (moldoveni, ucraineni, rusi, gagauzi, bulgari, romani, evrei, polonezi, tigani)
    and "altele, nedeclarata" (others and not stated, published together).
  - `10_Religia_Rne_ro.xls` — "Population by religions, in territorial aspect": counts by raion/municipality for
    10 religious groups, "fara religie" (without religion) and "nedeclarata" (not stated). The table is split
    over two page blocks (header repeated).
- **Not available by place of residence**: mother tongue and language usually spoken (table 8: country and
  urban/rural only), citizenship (table 11: country and urban/rural only), place of birth (migration tables).
- **Files** (versioned, CC BY 4.0):
  - `7_Populatia_pe_nation_localit_ro.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamintul_populatiei/vol_1/7_Populatia_pe_nation_localit_ro.xls (308736 bytes, SHA-256 d9bfc400217602573831685e7eb8aaef26b26fd7edfbc936a26377fead53ab10)
  - `10_Religia_Rne_ro.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamintul_populatiei/vol_1/10_Religia_Rne_ro.xls (33280 bytes, SHA-256 d09a003e4fbb3718c7268d9ed7471e8dbef35255f40aba3dd172fa18e0f0affb)
- **Transform**: `pipeline/transform_bns_moldova_census2004_timeline.py` -> `data/processed/moldova_bns_census2004_timeline.csv`
  (geometry: `data/boundaries/MDRAI2020.*`, geoBoundaries MDA ADM1; the 32 raioane, 2 municipalities and ATU
  Gagauzia of the 2004 tables are the units created by the 2003 territorial reform, unchanged since).
