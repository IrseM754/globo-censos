# INE (Spain) — Censos de Población y Viviendas 2001: nationality and country of birth (timeline)

- **Publisher**: Instituto Nacional de Estadística (INE), Spain.
- **System**: 2001 census query system, "Censos de Población y Viviendas 2001. Resultados definitivos"
  (https://www.ine.es/censo/es/inicio.jsp). Session: GET https://www.ine.es/censo/es/seleccion_colectivo.jsp?fType=1 (geographic scope "Nacional"),
  GET https://www.ine.es/censo/es/estructura.jsp?k=MDDB.COLECTIVO_P1 (population "Todas las personas"), then the PC-Axis export
  POST https://www.ine.es/censo/PcAxis with `cache=false&k=MDDB.COLECTIVO_P1&_IDIOMA=<ES|EN>&s=1&m=SPERSONAS&r=<rows>&c=<columns>`.
- **Tables** (rows x columns; unit: persons; no filters):
  - PROVINCIA x PAIS
  - PROVINCIA x PAIS_LN
  - CCAA x PAIS
  - CCAA x PAIS_LN
  `_en` files: the same tables in INE's English edition (labels only; figures identical, checked by the transform).
- **Reference date**: 1 November 2001 (census day).
- **Download date**: 2026-12-02
- **Licence / reuse**: INE open data, free reuse citing INE as the source (https://www.ine.es/dyngs/AYU/index.htm?cid=1304).
- **Not available**: country detail by municipality (refused by the system for statistical confidentiality).
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files** (SHA-256):
  - `PROVINCIA_PAIS.px` — 06b036651980c8f2c68222096f4549a2bd07a1c29552575f50ca1a0f98b2edd3
  - `PROVINCIA_PAIS_en.px` — 2fb5f47bf208936ce6236f7678ecd43984476ca5666f63ff334ae04da5ece143
  - `PROVINCIA_PAIS_LN.px` — e4ee60d5197ed68e92b9f2954f90772bd30ea7af2c669e1866cc38a39964d4b5
  - `PROVINCIA_PAIS_LN_en.px` — 3ae8b38253c05f2200401743059c57a09cd690b87210e8e1b766bfae1433636a
  - `CCAA_PAIS.px` — db04e2e08311ed083969387998473e9e88319bf4fcaf062f504dfab153537239
  - `CCAA_PAIS_en.px` — 69871d4fa6593d523b04a73a60de0c9b0d256914d86f98777585a675ffc6f041
  - `CCAA_PAIS_LN.px` — c789e8c9cafb90a831977ea9b9757928f9600aada031b6abe25863b3180da75a
  - `CCAA_PAIS_LN_en.px` — e355ea06feb6a1b7ee7fb2cabe5d694c9f7f422014ccad417528ea423f1c89ab
