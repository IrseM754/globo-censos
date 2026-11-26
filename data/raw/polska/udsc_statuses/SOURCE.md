# UdSC — valid residence documents of foreigners by citizenship and voivode office (Office for Foreigners, Poland)

- **Publisher**: Urząd do Spraw Cudzoziemców (UdSC, Office for Foreigners), Poland — statistics portal
  https://migracje.gov.pl/statystyki/ («Aktualne dokumenty» = persons holding a valid residence document).
- **API**: https://migracje.gov.pl/wp-json/udscmap/v1 (public WordPress REST API of the statistics app, no key). Queries: `statuses/poland` {'fields': 'total,institution,country', 'groupBy': 'institution,country', 'limit': 100000}, `statuses/poland` {'fields': 'total,status', 'groupBy': 'status'}, `status` {'limit': 1000}, `country` {'limit': 1000}, `institution` {'authorityCode': 'WOJ', 'limit': 1000}, `institution/810` {}.
- **Catalogue**: dane.gov.pl dataset 948 «Wnioski decyzje oraz liczba aktualnych dokumentów pobytowych z zakresu
  migracji cudzoziemców» (https://dane.gov.pl/pl/dataset/948), update frequency daily, **licence CC0 1.0**.
- **Download date / reference date**: 2026-11-26 (live stock of documents valid on the download day; the API gives no
  other reference date).
- **Coverage**: statuses present in the stock: Pobyt czasowy (1,438,994); Pobyt stały (639,619); Pobyt rezydenta długoterminowego UE (188,384); Ochrona uzupełniająca (25,329); Status uchodźcy (4,282). Total 2,296,608 persons. **Not included**: temporary
  protection (ochrona czasowa), registration of EU citizens' stay and residence cards of EU citizens' family members
  — a subset of foreign residents (QUESTIONS.md Q67).
- **Regional key**: issuing authority — 16 voivodes (one per voivodeship, field `region`/`area` = ISO 3166-2:PL) and
  the Head of the Office (institution 810, second instance; only in the national total).
- **Files** (SHA-256):
  - `statuses_by_institution_country.json` — f07b72c689e8bcddb40c69c24b1084f4ff1e19ac6c2a56ec05fdfa5cccf32d32
  - `statuses_by_status.json` — 3908cb95863b42e4cd18bd25d92c4c808b7b6790f9790c3658b6dc1a9a9cc405
  - `status.json` — 911b3106cbf7ee2e5a82b50c7234288de99bb60acaf828dfad9d26cf8f64fe6a
  - `country.json` — 8abbc16dfa1e6a492dd2f224362e417d5a5d24fb961f19a3f418d77204e29352
  - `institution_voivodes.json` — 163b39ee5dcdc0486cab5621cda26e47469a5dd503ae60bb58d26283c0d94272
  - `institution_810.json` — c682ad898bccc582ecb6b0218352e57bdde8844672d5a3d3fd7da84a77973a96
- Transform: `pipeline/transform_udsc_poland.py` (nationality-mode variant, QUESTIONS.md Q67).
