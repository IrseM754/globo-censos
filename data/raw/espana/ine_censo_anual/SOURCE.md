# INE (Spain) — Censo de Población anual (annual Population Census), municipalities, 2026

- **Publisher**: Instituto Nacional de Estadística (INE), Spain. Operation 463 «Censo de Población» (yearly census
  from 2021, built from the municipal registers and other administrative records; reference date 1 January).
- **Tables** (pages https://www.ine.es/jaxiT3/Tabla.htm?t=<id>):
  - 66323: population by sex and country of nationality (main nationalities), municipalities
  - 66322: population by sex and country of birth (main countries), municipalities
- **Files served**: https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/<id>.csv (full table, all years, three sexes; Last-Modified Tue, 24 Nov 2026 10:00:09 GMT). Only the lines with
  `Periodo` = 2026 and `Sexo` = `Total` are kept, unchanged (UTF-8 with BOM, although the server declares ISO-8859-15; `;`-separated, header first), in
  `<id>_total_2026.csv.gz` (git-ignored: regenerate with `pipeline/download_ine_spain_censo_anual.py`).
- **Category labels**: Tempus3 API `https://servicios.ine.es/wstempus/js/<ES|EN>/VALORES_GRUPOSTABLA/<id>/<group>` in the Spanish (ES) and English (EN)
  editions (same value ids): `<id>_categories_es.json`, `<id>_categories_en.json`.
- **Download date**: 2026-11-27
- **Reference date**: 1 January 2026 (newest `Periodo` in the tables on the download date).
- **Licence / reuse**: INE open data (www.ine.es/datosabiertos, also on datos.gob.es), reusable under INE's
  conditions of reuse (https://www.ine.es/dyngs/AYU/index.htm?cid=1304: free reuse citing INE as the source).
- **Universe**: resident population.
- **Files** (SHA-256):
  - `66323_total_2026.csv.gz` — 68e0e402522e9e3f8bdf793cefbc7c70f79a26246071a7084148433f2030f1d1
  - `66323_categories_es.json` — 8e6e74ed82882441cbbb123c20020e5199e6102a80ac370a55448c93bbe26d26
  - `66323_categories_en.json` — 9bc51539c26f6537510442fb46c8331075a58a0cf429cbfafa4fc31e0c758e1a
  - `66322_total_2026.csv.gz` — 6ceb9d1f1fdf32dbe191f83eb1c9985506c5c260a5f51135628498b750fa98f6
  - `66322_categories_es.json` — 12a53725f0deb3c4279a08b26caf75b015819598f22315abcdc80cd6b3de6903
  - `66322_categories_en.json` — 74efbf3bff9474aab37d5dd7e899d9f2b0e44ee4659285f12cd13cfed130b312
