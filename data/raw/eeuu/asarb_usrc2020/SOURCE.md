# ASARB — 2020 U.S. Religion Census: Religious Congregations & Adherents Study

- **Source page**: https://www.usreligioncensus.org/node/1639
- **Download date**: 2026-11-18
- **Citation (as requested by ASARB)**: Clifford Grammich, Erica Dollhopf, Mary Gautier, Richard Houseal,
  Dale E. Jones, Alexei Krindatch, Richie Stanley, and Scott Thumma. 2022. 2020 U.S. Religion Census:
  Religious Congregations & Adherents Study. Association of Statisticians of American Religious Bodies.
- **Licence**: Copyright (c) 2022 by the Association of Statisticians of American Religious Bodies (ASARB),
  all rights reserved. The ASARB FAQ allows use of the data in studies, reports or analyses but not
  redistribution or republication. Project decision (QUESTIONS.md Q7 = D): the figures are shown citing
  ASARB; the raw workbooks are **not versioned** (see .gitignore) and are regenerated with
  `pipeline/download_asarb_usrc.py`. Asking ASARB for permission is a Phase 7 task.
- **Reference year**: 2020.
- **Files** (saved as published; not in git):
  - `2020_USRC_Group_Detail.xlsx` — https://www.usreligioncensus.org/sites/default/files/2023-06/2020_USRC_Group_Detail.xlsx (8460461 bytes, SHA-256 06d42b268029e828a68b033282573a160ffe5f512a6d1c991288b919324329d1)
  - `2020_USRC_Summaries.xlsx` — https://www.usreligioncensus.org/sites/default/files/2023-06/2020_USRC_Summaries.xlsx (525846 bytes, SHA-256 f6ba1441ca21eb4e9cfceea61718e3c09b90da355389576dd9eb6c1962830915)
- **Sheets used** (transform: `pipeline/transform_asarb_usrc.py`):
  - `2020_USRC_Group_Detail.xlsx`, sheet "2020 Group by County": adherents of each religious group by county
    (FIPS) -> `religious_adherents`, level `county`.
  - same workbook, sheet "2020 Group by State": the same by state -> level `state`.
  - same workbook, sheet "2020 Group by Nation": the same for the whole country (50 states and DC, as published)
    -> level `nation`, region_id `US`.
  - `2020_USRC_Summaries.xlsx`, sheets "2020 County Summary" / "2020 State Summary" / "2020 US Summary": total
    adherents per region, used only to check that the group figures add up exactly to the published total.
- **What the figures are**: adherents of congregations of each reporting group (partly estimated by the
  study itself), **not** the total population; groups that reported congregations but no adherent figure
  are not in the partition (empty cells in the workbook). No "unaffiliated" category is published, and
  none is computed. share = adherents of the group / total adherents published for the region.
- **Geography**: 2020 county FIPS. Connecticut's 8 historical counties no longer exist in the CB2024
  geometry (replaced by 9 planning regions in 2022) and are not re-aggregated: Connecticut counties are
  `no data` at county level (state level is available). Puerto Rico and the island areas are not covered.
