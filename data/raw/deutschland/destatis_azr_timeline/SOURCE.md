# Destatis — Fachserie 1 Reihe 2 «Ausländische Bevölkerung – Ergebnisse des Ausländerzentralregisters», 2005, 2015, 2020

- **Publisher**: Statistisches Bundesamt (Destatis). Editions archived in the Statistische Bibliothek
  (series page: https://www.statistischebibliothek.de/mir/receive/DESerie_mods_00000018).
- **Download date**: 2026-12-03
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0,
  https://www.govdata.de/dl-de/by-2-0); the editions state «Vervielfältigung und Verbreitung, auch auszugsweise,
  mit Quellenangabe gestattet». Source: Statistisches Bundesamt (Destatis).
- **Reference dates**: 31 December 2005, 31 December 2010 (table 3 of the 2015 edition: the 2010 edition is only a
  PDF), 31 December 2015, 31 December 2020. Shown as years 2005/2010/2015/2020 (as `destatis_azr2025` shows
  31 December 2025 as 2025), i.e. the timeline steps 1 January 2006/2011/2016/2021.
- **31 December 2000** (first step of the timeline, QUESTIONS.md Q125): Germany only, from table 3 of the 2005
  edition (Germany 1998-2005). That table gives no figure for the citizenship of the former Yugoslavia / Serbia and
  Montenegro before 2004, so those persons are inside the residual of citizenships not shown separately. The
  editions before 2003 are scanned PDFs only (no Länder figures for 2000).
- **Population covered**: foreign residents only (persons without German citizenship registered in the
  Ausländerzentralregister); never subtracted from another source (QUESTIONS.md Q58).
- **Tables used**: table 10 (Länder x selected citizenships, with continent subtotals), table 3 (Germany, selected
  citizenships over 8 years), table 18 (Länder, Regierungsbezirke and Kreise on the territory of the reference
  date x the 5 most frequent citizenships, ISO alpha-2 codes; 2015 and 2020 editions), table 1 (totals 1871 onwards,
  only used by the tests). Kassel city + district and Cottbus + Spree-Neiße are published only together; the
  Saarland has no Kreis figures. The 2020 edition rounds every figure to a multiple of 5 («.» = secret).
- **Files** (SHA-256):
  - `2010200057005.xls`: https://www.statistischebibliothek.de/mir/servlets/MCRFileNodeServlet/DEHeft_derivate_00001495/2010200057005.xls (edition record https://www.statistischebibliothek.de/mir/receive/DEHeft_mods_00004092; reference date 31 December 2005; 3618304 bytes, SHA-256 aa7a11aed9860e36ebe6b4309a95d19bebdc86cae3799d2ffd7fcdb83dac78ea)
  - `2010200157005_korr03082016.xlsx`: https://www.statistischebibliothek.de/mir/servlets/MCRFileNodeServlet/DEHeft_derivate_00023453/2010200157005_korr03082016.xlsx (edition record https://www.statistischebibliothek.de/mir/receive/DEHeft_mods_00042099; reference date 31 December 2015 (and 31 December 2010 from table 3); 8269775 bytes, SHA-256 55d84ca564d559d9223593acffc2e92cc302eed8078003ce9245391612968f89)
  - `2010200207005_akt12042021.xlsx`: https://www.statistischebibliothek.de/mir/servlets/MCRFileNodeServlet/DEHeft_derivate_00060218/2010200207005_akt12042021.xlsx (edition record https://www.statistischebibliothek.de/mir/receive/DEHeft_mods_00134482; reference date 31 December 2020; 2318215 bytes, SHA-256 7ce6be80ec934f5e943b3cdef84636bdd36d51f446f7a76a10f4140874bec235)
  - `staat_codelist.json`: 25684 bytes, SHA-256 d99eb65c81934fecd9424f81c671dc516c867f040ecb5673a2f408b6af145bab
  - `eurostat_citizen_en.tsv`: 9417 bytes, SHA-256 d91972a6018f3392401a7ee6bb17405a2369a15c47a0e75039bcffa1dcd7460d
- **Code lists** (only to name the ISO codes of table 18 and for the English display names; no figures):
  - `staat_codelist.json`: Destatis «Codeliste Staat» version 2026-08-05, XRepository (KoSIT):
    https://www.xrepository.de/api/version_codeliste/urn:de:bund:destatis:bevoelkerungsstatistik:schluessel:staat_2026-08-05/json. Source: Statistisches Bundesamt (Destatis).
  - `eurostat_citizen_en.tsv`: Eurostat SDMX code list ESTAT/CITIZEN, English labels: https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/codelist/ESTAT/CITIZEN/latest?format=TSV&lang=en.
    Licence: Eurostat reuse policy (CC BY 4.0), © European Union.
- **Access note**: the GENESIS-Online and regionalstatistik.de REST services refuse table data to the guest account
  («nicht berechtigt», checked 2026-12-03), so the published workbooks are used.
- **Reproduce**: `pipeline/download_destatis_azr_timeline.py`, then `pipeline/transform_destatis_azr_timeline.py`.
