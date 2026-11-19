# ČSÚ — Census 2021 open data: nationality, mother tongue, religious belief (Czech Statistical Office)

- **Page**: https://csu.gov.cz/produkty/vysledky-scitani-2021-otevrena-data (product 170359-23 "Výsledky sčítání 2021 - otevřená data"; links "Obyvatelstvo podle
  národnosti", "Obyvatelstvo podle mateřského jazyka – s jedním mateřským jazykem", "Obyvatelstvo podle
  náboženské víry", data and schema).
- **URLs**:
  - https://csu.gov.cz/docs/107508/8c121222-8d78-85ed-95d8-dc86246c5ba0/sldb2021_narodnost.csv?version=1.0
  - https://csu.gov.cz/docs/107508/285b4b02-b8e0-9ea3-e754-1b3c4e171cd2/sldb2021_narodnost-metadata.json?version=1.0
  - https://csu.gov.cz/docs/107508/87997b45-9487-ccd0-980c-1b879f337058/sldb2021_jazyk1.csv?version=1.0
  - https://csu.gov.cz/docs/107508/b8402eee-dc9b-c61b-b9c4-306b4cc6bc6d/sldb2021_jazyk1-metadata.json?version=1.0
  - https://csu.gov.cz/docs/107508/4250766c-69e6-3845-0eb4-580f7a692558/sldb2021_vira.csv?version=2.0
  - https://csu.gov.cz/docs/107508/1fa30e44-fccb-f0f4-4e74-8d7f5efe8541/sldb2021_vira-metadata.json?version=1.0
- **Download date**: 2026-11-19
- **Licence**: CC BY 4.0 (https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu): cite the Czech Statistical Office and the licence; modified or derived
  figures must be marked as such (shares computed here are derived). Raw CSVs **not versioned** because of their
  size (~170 MB); regenerate with the script.
- **Reference year**: 2021 (census reference moment 26 March 2021; population with usual residence,
  indicator 3162 "Počet obyvatel s obvyklým pobytem").
- **Layout** (long CSV, one row per value): `hodnota` value, `<var>_cis`/`<var>_kod`/`<var>_txt` category
  (empty = total), `uzemi_cis`/`uzemi_kod`/`uzemi_txt` territory. Territory code lists used: 97 state,
  99 cohesion region (= NUTS2), 100 kraj (= NUTS3), 43 obec (municipality = GISCO LAU `CZ_<code>`).
  Not used: 101 okres, 65 ORP, 72 Prague administrative districts, 44 city districts.
  - `sldb2021_narodnost.csv`: nationality; "<X> celkem" counts every person who declared X alone or together with a
    second nationality (multiple response), all 79 categories in every territory; persons who did not declare a
    nationality (voluntary question) are not in this file.
  - `sldb2021_jazyk1.csv`: mother tongue, persons with ONE mother tongue by language, "Osoby se dvěma mateřskými
    jazyky" (persons with two mother tongues) and "Nezjištěno" (not ascertained). The country, cohesion regions
    and kraje list every category (exact partition); municipalities only a selection of languages, and not the
    persons with two mother tongues.
  - `sldb2021_vira.csv`: religious belief, one answer per person, exact partition in every territory
    (including "Bez náboženské víry", believers not affiliated to a church and "Neuvedeno" = not stated).
- **Files** (not versioned):
  - `sldb2021_narodnost.csv` (76109588 bytes, SHA-256 654e4a0508de116bdca6eefa890b8853d253be5627b7106eaa81b61e20869ad3)
  - `sldb2021_narodnost-metadata.json` (2626 bytes, SHA-256 b3f1e83bf51763da8cbe927c42909e1b2f8af4cbad9e0d9e489b113ae9f4f74b)
  - `sldb2021_jazyk1.csv` (13944413 bytes, SHA-256 3e99e9d801918748b4a3685c174a69fe3c37cff80131c30c46b1c6dc73367cf3)
  - `sldb2021_jazyk1-metadata.json` (2632 bytes, SHA-256 533e435b057f55774abbe116b59317d6d92f039297be17646629c0649d475771)
  - `sldb2021_vira.csv` (80039394 bytes, SHA-256 36ff3c185e876cf9ef2e7bccb3f030689cc541d39c3d2acd62fb38469b1ab20b)
  - `sldb2021_vira-metadata.json` (2634 bytes, SHA-256 5483f054e510d993d69c5179400e287fc90f2f3be7d7c8c57d41cd23312a643b)
- Transform: `pipeline/transform_czso_czechia.py`.
