# DST (Statistics Denmark) — members of the National Church (Folkekirken), 1 January 2000 (timeline)

- **Publisher**: Danmarks Statistik (DST).
- **Where**: "Nyt fra Danmarks Statistik" no. 225, 8 June 2000, "Kirkestatistik 1999" (PDF with a text layer,
  https://www.dst.dk/nytudg/676), table "Folkekirkens medlemmer og de kirkelige handlinger"; population from
  StatBank table BEFOLK1 "Befolkningen 1. januar efter køn, alder, civilstand og tid" (API
  https://api.statbank.dk/v1/data, POST, JSON-stat, lang=da; year 2000, every other variable eliminated).
- **Reference date**: 1 January 2000 (members of the National Church as recorded in the Central Person Register,
  CPR; population of the same day).
- **Download date**: 2026-12-05
- **Licence**: DST open data, free reuse with source attribution (Creative Commons Attribution 4.0,
  https://www.dst.dk/en/OmDS/omdatabanken/licens); raw files versioned.
- **Files** (saved as downloaded):
  - `NR225.pdf` (34726 bytes) — 192339fd77a2daff25d45605d0fcd98e8d799cb0187322182fd67d1cf4d5fb81 — https://www.dst.dk/pukora/epub/Nyt/2000/NR225.pdf
  - `BEFOLK1_2000.json` (641 bytes) — 1fbe1123191a54f943e44f6f1eacabd25a4d45414f2a613b1f067ad3173142f5 — https://api.statbank.dk/v1/data
- **Used for** (`pipeline/transform_dst_church2000_timeline.py`): `national_church_membership`, Denmark (NUTS 0)
  only: the release gives percentages, not counts, for Copenhagen, the capital region, the other islands and
  Jutland, which are not regions of the map.
