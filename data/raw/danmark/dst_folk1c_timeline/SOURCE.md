# DST (Statistics Denmark) — FOLK1C: Population at the first day of the quarter by region, sex, age (5 years age groups), ancestry and country of origin, older years

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: FOLK1C — Population at the first day of the quarter by region, sex, age (5 years age groups), ancestry and country of origin (https://www.statbank.dk/FOLK1C)
- **API**: https://api.statbank.dk/v1/data (POST, CSV with codes and labels, lang=en).
- **Selection**: periods 2011K1, 2016K1, 2021K1 (first quarter: 1 January), both sexes, all ages, all ancestries, every region (Denmark, regions, municipalities) and every country of origin.
- **1 January 2000** (first position of the timeline, QUESTIONS.md Q125; FOLK1C starts in 2008): discontinued
  table BEF3 — Population 1 January by region, age, sex, ancestry, citizenship and country of origin, 1979/1980-2006 (https://www.statbank.dk/BEF3), periods 2000, 2001, 2006 (the baseline and the
  timeline years before 2008), region "000 All Denmark" only (its other regions are the counties and municipalities of
  before the 2007 reform), every category of IELAND, every other variable eliminated (totals): `BEF3_<year>.csv`;
  the same with IELAND eliminated too (published total): `BEF3_<year>_total.csv`.
- **Download date**: 2026-12-04
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest quarter comes from `../dst_folk1c/`.
- **Files** (SHA-256):
  - `FOLK1C_2011.csv` — 50008ec364551e2d67beb0fda80e5489c51a275e6ca852263bcffd647bb943d0
  - `FOLK1C_2016.csv` — a99c143facb7edc3a550f155e729400570a0a2f23e03447d2f9e3b955ca8945f
  - `FOLK1C_2021.csv` — 320da62f3f2107a38e482a92c3badf003303b2aa1d16b708e1b6d5278319e829
  - `BEF3_2000.csv` — befa7e51583bbbdc68daa5fe7ef09cd89e11807dc54adf207d5954b384f11f1d
  - `BEF3_2000_total.csv` — e5a932d9b72d85d76fb3efeb1242d92f127e31fa281311c0d67ef7879d5c830d
  - `BEF3_2001.csv` — cf688402c37b38668a1457e9d8af85e127514ac71dbbd14dec7508f5e441ee8f
  - `BEF3_2001_total.csv` — 1da77d3f7d0a753cdcbb698e77cf979c944f4abddc5cfb64683c76a485628bfc
  - `BEF3_2006.csv` — 2d84a9a1ac464408f154bf320c078198e6df99768dae7af4e6a822ae3982b0c6
  - `BEF3_2006_total.csv` — a567f62f6edc9668fb3d5dce8bd6e797871ce807a566da4f15d1e029616d4342
