# Destatis — Statistischer Bericht «Ausländische Bevölkerung 2025» (Ausländerzentralregister)

- **URL**: https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Migration-Integration/Publikationen/Downloads-Migration/statistischer-bericht-auslaend-bevoelkerung-2010200257005.xlsx?__blob=publicationFile (listed on https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Migration-Integration/_inhalt.html)
- **Download date**: 2026-11-26
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0); source: Statistisches
  Bundesamt (Destatis), 2026.
- **Reference date**: 31 December 2025 (foreign population registered in the Central Register of Foreigners).
- **Population covered**: foreign residents only (persons without German citizenship); never subtracted from
  another source (QUESTIONS.md Q58). Report series 12521 (Ausländerstatistik).
- **Tables used**: csv-12521-10 (Germany, every citizenship), csv-12521-08 (Länder, selected citizenships),
  csv-12521-13 (Kreise and NUTS 2 regions, 5 most frequent citizenships and total), plus the layout sheet
  12521-10 for the German names with umlauts. Some Kreise are only published together (Kassel city + district,
  Cottbus + Spree-Neiße, the whole Saarland).
- **File**: `statistischer-bericht-auslaend-bevoelkerung-2010200257005.xlsx` (3034113 bytes, SHA-256 e257851e580f3069228041402b3136254468c88d7da5eb0e86f4680e4a0c0509).
- **Code lists** (only to join the Kreis table's ISO alpha-2 codes to the Destatis country keys of the Germany
  table, and for the English display names; no figures):
  - `staat_codelist.json`: Destatis «Codeliste Staat» version 2026-08-05 (Staats- und
    Gebietssystematik, Statistisches Bundesamt), published on XRepository (KoSIT): https://www.xrepository.de/api/version_codeliste/urn:de:bund:destatis:bevoelkerungsstatistik:schluessel:staat_2026-08-05/json
    (25684 bytes). Source: Statistisches Bundesamt (Destatis).
  - `eurostat_citizen_en.tsv`: Eurostat SDMX code list ESTAT/CITIZEN, English labels: https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/codelist/ESTAT/CITIZEN/latest?format=TSV&lang=en
    (9417 bytes). Licence: Eurostat reuse policy (CC BY 4.0), © European Union.
- **Reproduce**: `pipeline/download_destatis_azr.py`.
