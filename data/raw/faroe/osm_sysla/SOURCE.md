# Faroe Islands regions (sýslur) — OpenStreetMap

- **Publisher**: OpenStreetMap contributors, main API v0.6 (https://api.openstreetmap.org/api/0.6).
- **Relations**: country relation 52939 (Føroyar, admin_level 2) and its 6 "subarea" members, the sýslur
  (admin_level 6): Eysturoyar sýsla (3731148), Norðoya sýsla (3729316), Sandoyar sýsla (1423027), Streymoyar sýsla (3729343), Suðuroyar sýsla (3729247), Vága sýsla (3729300).
- **Download date**: 2026-11-24
- **Licence**: Open Data Commons Open Database License 1.0 (https://www.openstreetmap.org/copyright). Cited as
  "© OpenStreetMap contributors (ODbL)".
- **Why this source**: no official geometry of the Faroese regions was found; geoBoundaries has only the country
  outline. QUESTIONS.md Q41 = A: the six OSM sýslur, with the census units N-streymoy and S-streymoy added into
  Streymoy.
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_faroe_regions.py`):
  - `country_52939.osm.xml` — https://api.openstreetmap.org/api/0.6/relation/52939 (8633 bytes, SHA-256 f5f6dbc00f4e07b600ce5e1f992bd777be65857370101b6a5181a8d5fa17c628)
  - `sysla_3731148.osm.xml` — https://api.openstreetmap.org/api/0.6/relation/3731148/full (1618675 bytes, SHA-256 7ae74916c1661fb86e67bdd327c7b910a3417384b745d99a973d11c4f10d98cc)
  - `sysla_3729316.osm.xml` — https://api.openstreetmap.org/api/0.6/relation/3729316/full (3207096 bytes, SHA-256 4431067fdaa195798766468ef59d1b893b8d1514d6ab86865c2ba2d05c53a945)
  - `sysla_1423027.osm.xml` — https://api.openstreetmap.org/api/0.6/relation/1423027/full (746949 bytes, SHA-256 f51c08b96386065af497a4ca2bd2c00f284ebc21cd678c4b32bf23b2293a97c2)
  - `sysla_3729343.osm.xml` — https://api.openstreetmap.org/api/0.6/relation/3729343/full (2639909 bytes, SHA-256 2d63832f3e8acdd567dac5bb4b7d4fb5e24efb331665e3e9021191c8c46ddf5a)
  - `sysla_3729247.osm.xml` — https://api.openstreetmap.org/api/0.6/relation/3729247/full (2337562 bytes, SHA-256 b090e79549782dd4388e40ba2451535775d28163fa8db63b8c6c092b193e550b)
  - `sysla_3729300.osm.xml` — https://api.openstreetmap.org/api/0.6/relation/3729300/full (1725666 bytes, SHA-256 116f40282fb07b77729210f6137035a7bf9806dc61360bed08f203d0cb1e964a)
- **Transform**: `pipeline/transform_boundaries_faroe_regions.py` -> `data/boundaries/FOSYS2026.*` and the whole-Faroe polygon `FOADM2026.*` (union of the sýslur).
