# INS — TEMPO-Online POP105A: usually resident population on 1 January by county (Romania)

- **Publisher**: Institutul National de Statistica (INS), Romania — TEMPO-Online database.
- **Table**: POP105A — Populatia rezidenta la 1 ianuarie pe grupe de varsta si varste, sexe si medii de rezidenta, macroregiuni, regiuni de dezvoltare si judete; last update 10-09-2026.
- **API**: http://statistici.insse.ro:8077/tempo-ins/matrix/POP105A (dimensions, JSON) and http://statistici.insse.ro:8077/tempo-ins/pivot (values, CSV), no key. Query: age "Total", sex
  "Total", area of residence "Total", every territory, year 2026.
- **Download date**: 2026-11-27
- **Licence**: no reuse licence found for INS data; shown citing the source (Institutul National de Statistica,
  TEMPO-Online). **Raw files not versioned** (CLAUDE.md): regenerate with `pipeline/download_ins_population.py`.
- **Reference date**: 1 January 2026 (usually resident population).
- **Files**:
  - `POP105A.matrix.json` — http://statistici.insse.ro:8077/tempo-ins/matrix/POP105A (18012 bytes, SHA-256 af4b545208fae334a0999c38727cbeeed46ad81384e6de8d70d1f5badfa3532a)
  - `POP105A.csv` — http://statistici.insse.ro:8077/tempo-ins/pivot (POST, encQuery 1:105:108:112,21295,5726,3068,3069,3075,...) (3801 bytes, SHA-256 3ff759bbc04c9b4b91a4abd4c9f69419e37b716333512131d86e6428befc7ffb)
- **Use**: total population of Romania, its development regions (NUTS 2) and counties (NUTS 3), shown as the region's
  population (Phase 0c F2), never mixed with the map shares.
