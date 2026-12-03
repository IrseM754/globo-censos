# DST (Statistics Denmark) — FOLK1B: Population at the first day of the quarter by region, sex, age and citizenship, older years

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: FOLK1B — Population at the first day of the quarter by region, sex, age and citizenship (https://www.statbank.dk/FOLK1B)
- **API**: https://api.statbank.dk/v1/data (POST, CSV with codes and labels, lang=en).
- **Selection**: periods 2011K1, 2016K1, 2021K1 (first quarter: 1 January), both sexes, all ages, every region (Denmark, regions, municipalities) and every citizenship.
- **1 January 2000** (first position of the timeline, QUESTIONS.md Q125; FOLK1B starts in 2008): discontinued
  table BEF2A — Population 1 January by region, sex, marital status, age and citizenship, 1979/1980-2006 (https://www.statbank.dk/BEF2A), period 2000, region
  "000 All Denmark" only (its other regions are the counties and municipalities of before the 2007 reform), every
  category of STATSB, every other variable eliminated (totals): `BEF2A_2000.csv`; the same with
  STATSB eliminated too (published total): `BEF2A_2000_total.csv`.
- **Download date**: 2026-12-03
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest quarter comes from `../dst_folk1b/`.
- **Files** (SHA-256):
  - `FOLK1B_2011.csv` — ea2ea84b8203ee381176e89c4b311fffacd0684b005d03e25c52040e646e452c
  - `FOLK1B_2016.csv` — 9284500e869e83f1243b47ea434f6d3ffdb378cfea9bfab124763911726f5596
  - `FOLK1B_2021.csv` — ffea2c0a6965ece037f9817f6ff51f981d2198142b85606967be6f738c1b57b0
  - `BEF2A_2000.csv` — 5482bce6018308899febabde12c299d559f8dbe4c707b611a1eedc9bdc28af27
  - `BEF2A_2000_total.csv` — e5a932d9b72d85d76fb3efeb1242d92f127e31fa281311c0d67ef7879d5c830d
