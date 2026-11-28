# ISTAT — Popolazione residente per cittadinanza o paese di nascita (demo.istat.it, RCS)

- **Page**: https://demo.istat.it/app/?i=RCS&l=it («Popolazione residente al 1° gennaio per sesso, comune e singola cittadinanza o paese
  di nascita dal 2002», tab «Area download»). Files: `https://demo.istat.it/data/rcs/Dati_RCS_<cittadinanza|nascita>_<year>.zip`.
- **Download date**: 2026-11-28
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes
  (https://www.istat.it/note-legali/); source: Istat, demo.istat.it.
- **Reference date**: 1 January 2025. Whole resident population (Italian citizens included), from the
  municipal population registers made consistent with the permanent population census. Newest year with a
  breakdown by country on the download date (for 1 January 2026 only foreign residents by sex and age
  are published so far).
- **Content**: one row per territory × country of citizenship (or of birth): Anno, Codice Istat,
  Denominazione, Codice stato, Stato, Zona, Continente, Maschi, Femmine, Totale. Territories: municipalities
  (6-digit ISTAT code), provinces (3 digits), regions (2 digits), macro-areas (1 digit) and Italy.
  Citizenship includes «Apolide» (stateless).
- **Country names**: ISTAT SITUAS (https://situas.istat.it), report «Elenco codici e denominazioni delle
  unità territoriali estere» (`https://situas-servizi.istat.it/publish/reportspooljson?pfun=466&pdata=01/01/2025`): ISTAT country code, Italian and
  official English name, ISO 3166 codes. Same licence (CC BY 4.0, Istat). Used for the English labels.
- **Files**:
  - `Dati_RCS_cittadinanza_2025.zip` (1992251 bytes, SHA-256 c9c38b139ede112976d11eceabea280a59f53ca64567ca6f62e71fa8e24fa62a; contains `Dati_cittadinanza_2025.csv`)
  - `Dati_RCS_nascita_2025.zip` (2673798 bytes, SHA-256 9bf5b19409dda069cbaf68aa516a3800df147ebd012c58fb6d8ec5c67244364b; contains `Dati_nascita_2025.csv`)
  - `situas_paesi_esteri_2025.json` (90888 bytes, SHA-256 b0093db6f9882c7bf47f6fa92a73fcda11bb818690544a17ab105db2bcb66cdb; SITUAS report 466, «Elenco codici e denominazioni delle unità territoriali estere», reference date 01/01/2025)
- **Reproduce**: `pipeline/download_istat_rcs.py`.
