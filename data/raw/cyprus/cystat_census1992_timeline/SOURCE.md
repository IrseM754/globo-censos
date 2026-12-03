# CYSTAT — Census of Population 1992 (Cyprus), from the comparative tables of the 2001 census volume (timeline)

- **Publisher**: Statistical Service of Cyprus (CYSTAT).
- **No file of its own**: CYSTAT publishes no machine-readable table of the 1992 census. The figures are read from
  "Census of Population 2001, Volume I: General Demographic Characteristics" (Greek/English, released 17 Feb 2004,
  ISBN 9963-34-413-5), part "Comparative tables as at 1992 and 2001 censuses", **Table I "Selected indicators as at
  1992 and 2001 censuses"** (printed page 39), columns "1992 - Census":
  - `../cystat_census2001_timeline/CENSUS_OF_POPULATION_2001-VOL.1.pdf` —
    https://library.cystat.gov.cy/Documents/Publication/CENSUS%20OF%20POPULATION%202001-VOL.1.pdf
    (4995564 bytes, SHA-256 c4863897aaadfe76d291beea2050c6bb7e907fb43a99b4593d4b984f63445494; downloaded
    2026-12-03 by `pipeline/download_cystat_cyprus_census2001_timeline.py`).
- **Checked on**: 2026-12-03.
- **Reference date**: census of **1 October 1992**, enumerated population of the area under the effective control
  of the Government of the Republic of Cyprus (602 025 persons). Reference year 1992.
- **Rows used**: "Enumareted population" (as printed), "Citizenship: Cypriots / Non Cypriots", "Ethnic/Religious
  group: Greek Cypriot, Armenian, Maronite, Latin, Turkish Cypriot, Not Stated" (Cypriot citizens only). The two
  citizenship rows add up to 601 743; the 282 persons not in them are kept as an explicit residual.
- **Licence**: Volume I states "Copyright: 2004, Republic of Cyprus ... Quotations are permitted on the condition
  that the source is stated"; no open licence, treated as unclear (QUESTIONS.md Q36): **raw file not versioned**
  (already in .gitignore with the 2001 source); figures shown citing CYSTAT.
- **Not available**: religion, language, country of birth and any breakdown by district for 1992 (the comparative
  tables give only the population by district, age, marital status and education).
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_cystat_cyprus_census1992_timeline.py`.
