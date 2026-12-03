# DST (Statistics Denmark) — BEF5: Population 1 January by sex, age and country of birth, older years

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: BEF5 — Population 1 January by sex, age and country of birth (https://www.statbank.dk/BEF5)
- **API**: https://api.statbank.dk/v1/data (POST, CSV with codes and labels, lang=en).
- **Selection**: periods 2000, 2001, 2006, 2011, 2016, 2021 (1 January of each year), whole country (the table is national), sex and age
  eliminated (totals), every country of birth: `BEF5_<year>.csv`; the same with the country of birth eliminated too
  (published total): `BEF5_<year>_total.csv`.
- **Download date**: 2026-12-03
- **Reference date**: 1 January of each year (persons in the Central Person Register). 1 January 2000 is the first
  position of the timeline (QUESTIONS.md Q125).
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84, Q125); the newest year comes from `../dst_bef5/`;
  transform: `pipeline/transform_dst_denmark_bef5_timeline.py`.
- **Files** (SHA-256):
  - `BEF5_2000.csv` — 59b0ce7aada336d707d50bad69cf87000a2e4d28588a74607734cf954e6b3aab
  - `BEF5_2000_total.csv` — bf439bc3c586a6c9f64099d7a61affcd0ec412a6fb5236bf294187b3634bed84
  - `BEF5_2001.csv` — d0136e57fb6e56417a78e6ce7084a816494e2369cf042a571604db8df7caf6d2
  - `BEF5_2001_total.csv` — 2648973e71cbee8f2394eab30c7529ac9d8cfaf13ea1c2f0f40bc41b29b6e310
  - `BEF5_2006.csv` — 836cc67a8d1d2a9241172847844cb209b75e902d755b4a1a0c3cf55add1d4e4e
  - `BEF5_2006_total.csv` — 018b6b3d5d3215c5141056ace0a1f88dbb0d77512b3a3c848d21f8571fdeb233
  - `BEF5_2011.csv` — dbe8928a2bc228261dd22cc1bdbdc901d90388096372300e0037fa9ffd1edb09
  - `BEF5_2011_total.csv` — 3f39d820229dfee384987020895409204b3099200b949b034dfd23209c6b64ab
  - `BEF5_2016.csv` — d6e7ce5706ca00f2f15e48700c229577c1a2692504b25f3c73b8a551eec94c5d
  - `BEF5_2016_total.csv` — c52dd8249dbd5622aa3c8db6b064e92d331826c6f0bf9fd685817ec657b2aeed
  - `BEF5_2021.csv` — c73670189131a7040a67ca5b2cb1599b7f08492159e5d8c65ca141fc9453b740
  - `BEF5_2021_total.csv` — 151a05c580eb231823acd23dce9c832afd344c924cd4bd40ddf46b234cdde973
