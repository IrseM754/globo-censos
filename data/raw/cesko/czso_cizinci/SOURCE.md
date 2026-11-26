# ČSÚ — Foreigners by citizenship, age and sex (open dataset 290038), 31 December 2024

- **Publisher**: Český statistický úřad (ČSÚ, Czech Statistical Office), aggregated from the statistics of the
  Directorate of the Alien Police Service, Ministry of the Interior.
- **Dataset**: Cizinci podle státního občanství, věku a pohlaví - rok 2024 (id `290038r25`, catalogue record https://vdb.czso.cz/pll/eweb/lkod_ld.datova_sada?nazev=Cizinci_podle_statniho_obcanstvi_veku_a_pohlavi_rok_2024, modified 2025-07-02);
  documentation https://csu.gov.cz/docs/107508/4711685d-93fa-8eea-ff51-f5c5097a34b5/290038-22dds.htm.
- **URLs**:
  - data: https://csu.gov.cz/docs/107508/5af1c8d3-dd12-132f-e37c-22664e865ef1/290038-25data2024.zip
  - schema: https://csu.gov.cz/docs/107508/ae578b97-e030-3ced-19ee-29b572da5a05/290038-25schema2024.json
  - country code list 3228 (ČSÚ classification system iSMS), Czech and English editions:
    https://apl2.czso.cz/iSMS/do_cis_export?kodcis=3228&typdat=0&cisvaz=&datpohl=&cisjaz=203|8260&format=2&separator=%2C
- **Selection**: the whole dataset as published (Czechia and the 77 okresy, each okres with its kraj; every
  citizenship incl. stateless; totals and breakdowns by sex and five-year age group).
- **Universe**: FOREIGN RESIDENTS ONLY — persons who are not Czech citizens (EU citizens included) with temporary,
  long-term or permanent residence, a long-term visa or temporary protection; asylum holders are not included.
  Czech citizens are not in this dataset.
- **Download date**: 2026-11-26
- **Reference date**: 31 December 2024 (stock).
- **Licence / terms of use** (catalogue record): no copyrighted work, not a database protected by copyright or by
  the sui generis right, no personal data (data.gov.cz terms "neobsahuje autorská díla", "není autorskoprávně
  chráněnou databází", "není chráněna zvláštním právem pořizovatele databáze") → free reuse; source cited as ČSÚ.
  Raw files versioned.
- **Files** (SHA-256):
  - `290038-25data2024.zip` — b2d0e28d94cf969185b42e8618d9b91bf5248b8351dfefe6619c22ce1405ecc0
  - `290038-25schema2024.json` — d4a04e10321943b3cb501c8bc4005521689f20b3a15595050201bb920756de43
  - `cis3228_cs.csv` — ce86c78307fb5db29ba9db4647fcf978de1311429dc729354ddaa250708f945e
  - `cis3228_en.csv` — badce029c62f50b16f7ed6a9c6ead404f8c542a920b7ff283a2e542b2e412df2
- Transform: `pipeline/transform_czso_cizinci.py` (English names: the Eurostat CITIZEN code list saved with
  `data/raw/deutschland/destatis_azr2025/`, by the ISO code of the ČSÚ code list; else the ČSÚ English edition).
