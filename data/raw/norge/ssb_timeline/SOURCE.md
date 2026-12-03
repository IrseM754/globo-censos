# SSB (Statistics Norway) — population by citizenship, older years

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank and KLASS.
- **Tables** (PxWeb v0, https://data.ssb.no/api/v0/en/table/<table>, POST query, json-stat2, English edition):
  - 11366 — Population, by citizenship (M) (https://www.ssb.no/en/statbank/table/11366/): every region (country,
    counties, municipalities, historical codes included), every citizenship, contents "Persons", years 2016, 2021.
  - 05196 — Population, by sex, age and citizenship (https://www.ssb.no/en/statbank/table/05196/): whole country,
    every citizenship (the total "999" included), sex and age eliminated (both sexes, all ages), years 2000, 2001, 2006, 2011.
- **KLASS** (https://www.ssb.no/en/klass/): code changes of the classification of municipalities (131) from 2 January
  of each year of 11366 to 2024-01-01 (`klass_131_changes_<year>.json`, raw answer of
  https://data.ssb.no/api/klass/v1/classifications/131/changes?from=<year>-01-02&to=2024-01-02; "to" is exclusive).
- **Download date**: 2026-12-03
- **Reference date**: 1 January of each year (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125); the newest year comes
  from `../ssb/`.
- **Files** (SHA-256):
  - `11366.meta.json` — b204b89eed1b504119b0c4dd50993c0c83401d2318f291930e2370689cd4389d
  - `05196.meta.json` — 3bb9460125e44e0f1f687cd3296870587f07ffc354f9c2f61961f90da04289cb
  - `11366_2016.json` — 6afdd7d994289aefc35da0b8c2b847ed32e8e28cdd87099726c6f782a5bf8638
  - `11366_2021.json` — 50a0be2a1481460a5288e31cc4f17192384580cb90f02766f662b2578e96924a
  - `05196_2000.json` — a583c7446105a062aa546c8358781babb904ed3a7dfc9ebe68a45a796434f509
  - `05196_2001.json` — 124da0665c892825dbbaa4d804280bfb63d8f9d774cac8288e439f327fbd83cf
  - `05196_2006.json` — 71d63b2a2a4ea8bc5847f864dd9e88466cde0eb9bdda9f0b0ce2a413a4ef5d02
  - `05196_2011.json` — 16376725d4096dd85dee421fe926d043635feaf853117c20a139aead4cbbad48
  - `klass_131_changes_2016.json` — d724e624c8561fdb88d929298a52ee39f42c3039efe44b0adec4747c7ad3bb1c
  - `klass_131_changes_2021.json` — d2fcc0c16748671b0a2c6ca9f8a9e24a2d9a8b95656b70cbdf34d57c3810884c
- **Reproduce**: `pipeline/download_ssb_norway_timeline.py` + `pipeline/transform_ssb_norway_timeline.py`.
