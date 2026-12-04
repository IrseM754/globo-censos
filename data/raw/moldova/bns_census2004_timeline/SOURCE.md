# BNS Moldova — Population Census 2004: nationality and religion by raion; language, citizenship and place of birth for the country

- **Publisher**: National Bureau of Statistics of the Republic of Moldova (Biroul National de Statistica, BNS).
- **Page**: https://statistica.gov.md/ro/caracteristici-demografice-nationale-lingvistice-culturale-52_3669.html ("Recensamantul populatiei 2004" > "Caracteristici demografice, nationale, lingvistice,
  culturale"; same files linked from the English page
  https://statistica.gov.md/en/demographic-national-language-and-cultural-characteristics-52_3670.html).
- **Reference year**: 2004 (Population Census 2004; the census day is not stated on the results page). Population without the eastern raioane (Left Bank
  of the Dniester) and Bender municipality (footnote "*) Fara raioanele de Est si mun. Bender" of table 7). Table 7
  also lists localities of Causeni raion (Chitcani, Meresenii, Zahorna, Cremenciug, Gisca) and of Dubasari raion
  (Roghi) where the census was not carried out (de facto under Transnistrian jurisdiction); the raion figures
  are those published, without these villages.
- **Download date**: 2026-12-04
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
  - `8_Nation_Limba_vorbita__materna_ro.xls` — "Population by main nationalities, mother tongue and language
    usually spoken": rows "Republica Moldova" of both blocks (country only; also urban/rural, not used).
  - `11_Cetatenia_RM_ro.xls` — "Population by citizenship, age group, sex and area": block "Total", column
    "Total" (country only).
  - `1_Migratia.xls` (page https://statistica.gov.md/ro/migratia-populatiei-52_3671.html) — "Population by place
    of birth and main nationalities, in territorial aspect": block "TOTAL", column "Total" (country only).
- **Not available by place of residence**: mother tongue, language usually spoken, citizenship and place of
  birth (country and urban/rural only): shown for the whole country.
- **Files** (versioned, CC BY 4.0):
  - `7_Populatia_pe_nation_localit_ro.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamintul_populatiei/vol_1/7_Populatia_pe_nation_localit_ro.xls (308736 bytes, SHA-256 d9bfc400217602573831685e7eb8aaef26b26fd7edfbc936a26377fead53ab10)
  - `10_Religia_Rne_ro.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamintul_populatiei/vol_1/10_Religia_Rne_ro.xls (33280 bytes, SHA-256 d09a003e4fbb3718c7268d9ed7471e8dbef35255f40aba3dd172fa18e0f0affb)
  - `8_Nation_Limba_vorbita__materna_ro.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamintul_populatiei/vol_1/8_Nation_Limba_vorbita__materna_ro.xls (23552 bytes, SHA-256 bedb1755e15092bfef59cf104cba00e0ae427abc47a4592bf5c1f1db40791994)
  - `11_Cetatenia_RM_ro.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamintul_populatiei/vol_1/11_Cetatenia_RM_ro.xls (34304 bytes, SHA-256 2738f5bdcd0404bf6323e4d64620bb2de0fd5f48c9ac95c6f3060efbaded9cd4)
  - `1_Migratia.xls` — https://statistica.gov.md/files/files/Recensamint/Recensamintul_populatiei/migratia/1_Migratia.xls (106496 bytes, SHA-256 8b2a5011421556de103de6c73b3cf00811d9ca5efba60b8c9253f4e2588c8b01)
- **Transform**: `pipeline/transform_bns_moldova_census2004_timeline.py` -> `data/processed/moldova_bns_census2004_timeline.csv`
  (geometry: `data/boundaries/MDRAI2020.*`, geoBoundaries MDA ADM1; the 32 raioane, 2 municipalities and ATU
  Gagauzia of the 2004 tables are the units created by the 2003 territorial reform, unchanged since).
