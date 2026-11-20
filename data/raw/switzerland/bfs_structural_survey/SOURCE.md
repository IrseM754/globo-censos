# FSO — Structural Survey: main languages and religious affiliation by major region and canton (Federal Statistical Office, Switzerland)

- **Tables** (Excel, one sheet per year 2010–latest; looked up by FSO order number via the DAM API `https://dam-api.bfs.admin.ch/hub/api/dam/assets?orderNr=<n>`):
  - `je-d-01.08.01.02` "Hauptsprachen nach Grossregion und Kanton" (asset 36399475, published 2026-03-05): https://dam-api.bfs.admin.ch/hub/api/dam/assets/36399475/master
  - `je-f-01.08.01.02` "Langues principales selon la grande région et le canton" (asset 36399483, published 2026-03-05): https://dam-api.bfs.admin.ch/hub/api/dam/assets/36399483/master
  - `je-d-01.08.02.02` "Religionszugehörigkeit nach Grossregion und Kanton" (asset 36347568, published 2026-01-29): https://dam-api.bfs.admin.ch/hub/api/dam/assets/36347568/master
  - `je-f-01.08.02.02` "Appartenance religieuse selon la grande région et le canton" (asset 36347560, published 2026-01-29): https://dam-api.bfs.admin.ch/hub/api/dam/assets/36347560/master
- **Download date**: 2026-11-20
- **Licence / terms**: FSO terms of use, code **OPEN-BY** on each asset ("Open use. Must provide the source").
  Source to cite: Federal Statistical Office (FSO), Structural Survey (SE). Raw files versioned.
- **Survey**: the Structural Survey is an annual **sample survey** (about 200 000 persons) of the permanent resident
  population aged 15 or over living in private households (diplomats, international civil servants, their families
  and persons in collective households excluded). Figures are weighted extrapolations with a published 95 %
  confidence interval (± %); "( )" marks extrapolations from 49 or fewer observations; "X" = 4 or fewer
  observations, not published (data protection).
- **Main languages**: respondents could name up to three main languages, so the language columns add up to more
  than the population.
- **Religious affiliation**: one answer per person; the eight columns add up to the total.
- **Geography**: Switzerland, the 7 major regions (= NUTS 2) and the 26 cantons (= NUTS 3).
- **Files**:
  - `languages.d.xlsx` (306916 bytes, SHA-256 c83c075aaf5ba212b76fb5c09499ab4c08cdc981dfaa023cb0e8b69090002501)
  - `languages.f.xlsx` (219485 bytes, SHA-256 f8784579efeda26960285de2c0e7527c64d5d17f5a7f1a34f51ee1fe90aa41c5)
  - `religion.d.xlsx` (259686 bytes, SHA-256 69d302986881e7dbb849c451775e0cd3405d5163fed0a6105c90eb27c4a181d2)
  - `religion.f.xlsx` (258967 bytes, SHA-256 0dfdee004874ce44d44e17241327603fe96537d10fb476545e8a1abb76e6c48a)
- Transform: `pipeline/transform_bfs_switzerland_se.py`.
