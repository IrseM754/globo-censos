# SSB (Statistics Norway) — foreign-born population by country of birth, older years

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank.
- **Table**: 05185 — Foreign-born, by sex, country background (https://www.ssb.no/en/statbank/table/05185/)
- **API**: PxWeb v0, https://data.ssb.no/api/v0/en/table/05185 (POST query, json-stat2), English edition.
- **Selection**: `05185_<year>.json` every country background, sex eliminated (both sexes), contents
  "Foreign-born"; `05185_total_<year>.json` the same with the country eliminated (published total of the
  foreign-born); years 2000, 2001, 2006, 2011, 2016, 2021.
- **Coverage**: Norway as a whole only; foreign-born residents only (persons born in Norway are not in the table).
- **Download date**: 2026-12-03
- **Reference date**: 1 January of each year (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125); the newest year comes
  from `../ssb_05185/`.
- **Files** (SHA-256):
  - `05185.meta.json` — cdab94899360e4b7c686fca74c911c9f4f1d71cecb6a063cc1624cde66fa1ebf
  - `05185_2000.json` — 6cf06f1d54ec94776f54db03cd988561eae6ba492a4a2ac317bc8e033c33ec5e
  - `05185_total_2000.json` — 45cfe2093f9687c44ae0e9da4508269cbe5587d0475ad3deb92f51c6618154d8
  - `05185_2001.json` — 4d410c13580d30d4ea072a75d6419c8037474220e1def895f84b065f0e1ce6ab
  - `05185_total_2001.json` — 4d172d99918caf8ccacfc038e53feafe036624a7c8f978c3e57693fa564a7f80
  - `05185_2006.json` — c42f259010d9ac8144d68f369679996fb05f858e420f3a6d0af473bb6326400c
  - `05185_total_2006.json` — 7fd3595f2f72fd96c53b37b054e06282dc3dfff9eb5171c4fae99f7eb20b1808
  - `05185_2011.json` — 33a3aa033a999a4ff32d8217216a6489768934f1fba6164bf6814bfb6459f97f
  - `05185_total_2011.json` — cd2e2463ad1c0700365eb51988d6e244e2dc64ea7e36e0c8cde2041f2a8f2353
  - `05185_2016.json` — 929c187bc24782018d726134d0342c2280ea9ee7b6f7fb561d2521e6b81fd7bf
  - `05185_total_2016.json` — 062cb2865ba8ac5360d4101c27f3c68d2a26f3e730ae7671e871c286625d1405
  - `05185_2021.json` — 12f9db570fadee2d06a116bbe674262e4b58a98fdd7d289238a9e59994ae7715
  - `05185_total_2021.json` — f64016dbd2b850fd07964b4d6ebe099867321b7f53f6531a2baf2cf12337a71b
- **Reproduce**: `pipeline/download_ssb_norway_timeline.py` + `pipeline/transform_ssb_norway_timeline.py`.
