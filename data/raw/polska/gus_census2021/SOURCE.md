# GUS — National Population and Housing Census 2021 (NSP 2021): national-ethnic identity, language used at home, religious denomination (Statistics Poland)

- **Page**: https://stat.gov.pl/spisy-powszechne/nsp-2021/nsp-2021-wyniki-ostateczne/tablice-z-ostatecznymi-danymi-w-zakresie-przynaleznosci-narodowo-etnicznej-jezyka-uzywanego-w-domu-oraz-przynaleznosci-do-wyznania-religijnego,10,1.html ("Tablice z ostatecznymi danymi w zakresie przynależności narodowo-etnicznej, języka używanego
  w domu oraz przynależności do wyznania religijnego"; the three workbooks below were added on 20 Dec 2023).
- **URLs**:
  - https://stat.gov.pl/download/gfx/portalinformacyjny/pl/defaultaktualnosci/6536/10/1/1/przynaleznosc_narodowo-etniczna_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_terytorialnego_v2.xlsx
  - https://stat.gov.pl/download/gfx/portalinformacyjny/pl/defaultaktualnosci/6536/10/1/1/jezyk_uzywany_w_domu_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_terytorialnego.xlsx
  - https://stat.gov.pl/download/gfx/portalinformacyjny/pl/defaultaktualnosci/6536/10/1/1/przynaleznosc_wyznaniowa_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_terytorialnego_1.xlsx
- **Download date**: 2026-11-19
- **Licence**: GUS copyright notice (https://stat.gov.pl/copyright): no objection to copying files and pages, including into own
  works, on condition that the source is given. Source to cite: Statistics Poland (GUS), National Population and
  Housing Census 2021. Raw files versioned.
- **Reference year**: 2021 (census reference date 31 March 2021; final results).
- **Sheets used** (Polish only; GUS publishes no English edition of these tables):
  - `ethnicity.xlsx`: `TABL. 1` country (all identities, alphabetical), `TABL. 3` voivodeships (identities with
    at least 3 persons in the voivodeship), `TABL. 5` gminas (identities with at least 10 persons in the gmina).
    Respondents could give two national-ethnic identities, so the items add up to more than the population
    (footnote of every table).
  - `language_at_home.xlsx`: `TABL. 1`, `TABL. 3`, `TABL. 5`, same layout and thresholds; respondents could give
    more than one language.
  - `religion.xlsx`: `TABL.2` country (all denominations, flat list), `TABL.5` voivodeships (hierarchy of groups
    with the classification level in a column), `TABL.7` gminas (denominations with at least 10 persons in the
    gmina). One answer per person; the question was voluntary ("Odmawiający odpowiedzi" = refused).
  Region codes are TERYT: 2 digits voivodeship, 7 digits gmina (woj + powiat + gmina + gmina type).
- **Files**:
  - `ethnicity.xlsx` = `przynaleznosc_narodowo-etniczna_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_terytorialnego_v2.xlsx` (1909868 bytes, SHA-256 859f577cd22d4336aa4c08dc31a837a96122457c800fef9904c199fdb9ec7adb)
  - `language_at_home.xlsx` = `jezyk_uzywany_w_domu_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_terytorialnego.xlsx` (1623355 bytes, SHA-256 58e91490b4d760f9ee772b572269420c23b66c2eb69788fcedbdaf2c68de07c1)
  - `religion.xlsx` = `przynaleznosc_wyznaniowa_-_dane_nsp_2021_dla_kraju_i_jednostek_podzialu_terytorialnego_1.xlsx` (3479174 bytes, SHA-256 1db1fd02e7e7835db0917341d071c1b6cc2d1ec433ffcc03b4babdd305952dd3)
- Transform: `pipeline/transform_gus_poland.py`.
