# National Records of Scotland — Scotland's Census 2022, Flexible Table Builder (council areas)

- **Publisher**: National Records of Scotland (NRS), Scotland's Census 2022.
- **Tool**: Flexible Table Builder (SuperWEB2, WingArc) — https://www.scotlandscensus.gov.uk/webapi/home
  - Dataset: *Larger census geographies (Including Scotland and LA)* → **Person**.
  - Access as a guest after accepting the guest terms and conditions
    (https://www.scotlandscensus.gov.uk/webapi/jsf/terms.xhtml). The project owner authorised accepting them
    (QUESTIONS.md, Q30 = A, 2026-11-21). The terms require using outputs under the Open Government Licence and
    attributing NRS, not trying to identify individuals, and following NRS directions and system constraints.
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
  Attribution: "Source: National Records of Scotland, Scotland's Census 2022". Crown copyright.
- **Downloaded**: 2026-11-21 by Claude (agent), through the table builder running in the Claude desktop app's
  built-in browser. Each table was built as **rows = Council Area 2019 (all 32, "Select all at level")** ×
  **columns = the variable below (all categories)**, counting Individuals (default summation), then
  "Download Table" → "Comma Separated Value (.csv)".
- **Reference date**: Census day, 20 March 2022.
- **Disclosure control**: NRS randomly adjusts cells ("Cells in this table have been randomly adjusted to avoid the
  release of confidential data"). As a result the categories of a row can differ from the published row total by a
  few people (measured at download: at most 17 people, < 0.02 % of the council-area total). Cells are used as
  published, never re-estimated.

| File | Table builder variable | Matches published table |
|---|---|---|
| `UV201_ethnic_group_ca2019.csv` | Ethnic group - 21 groups, all (opened from the saved table "Ethnic group", UV201) | UV201 Ethnic group |
| `UV204_country_of_birth_ca2019.csv` | Country of birth - 24 groups, all | UV204 Country of birth |
| `UV205_religion_ca2019.csv` | Religion - 12 groups | UV205 Religion |
| `UV206_passport_region_ca2019.csv` | Passport region - 10 groups, all | UV206 Passports held |
| `UV212_main_language_ca2019.csv` | Main language (8 categories, incl. "Not applicable (aged less than 3)") | UV212 Main language |

- **Format**: SuperWEB2 CSV, UTF-8 (ASCII), CRLF. A header block (dataset, title, counting, filters), one header
  row of category labels, a `"Council Area 2019",` line, 32 council-area rows and a final **`Total`** row
  (= Scotland, 5,439,842 people in every table), followed by footnotes and a WingArc copyright line. UV201 has
  "All People" as its first column and includes the published sub-totals ("White: Total", …); the other tables
  have a trailing "Total" column.
- **Geography**: Council Area 2019 names as published by NRS; they correspond to the 32 Scottish `S12` codes in
  `data/boundaries/UKLAD2023.*` (match by name in the transform).
- **Refreshing**: there is no static file and no download script: the table builder is an interactive JSF
  application behind a terms-acceptance page. To refresh, repeat the steps above and replace the files.
