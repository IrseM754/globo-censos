# Belarus oblasts and Minsk city — geoBoundaries gbOpen BLR ADM1

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `BLR-ADM1-45462678`
  ("Oblast", 7 units, year represented 2005, built Dec 12, 2023).
- **Origin of the geometry**: geoBoundaries, CIESIN (sedac.ciesin.columbia.edu/data/collection/gpw-v3/maps/gallery/search?facets=region); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/BLR/ADM1/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/BLR/ADM1/geoBoundaries-BLR-ADM1.geojson
- **Download date**: 2026-11-23
- **Licence**: Creative Commons Attribution 3.0 License as stated by geoBoundaries (licence source: creativecommons.org/licenses/by/3.0/). Attribution
  "geoBoundaries (CIESIN)" is required.
- **Why this source**: GISCO NUTS does not cover Belarus and Belstat publishes no downloadable boundaries (its site
  resets every connection from the machine running the pipeline); PROGRESS.md Phase 0b R5 allows geoBoundaries,
  citing its origin, where there is no official geometry.
- **Caveat**: the boundaries represent 2005; the 2019 census figures refer to the oblasts and
  Minsk city as they were on 4 October 2019 (Minsk city has absorbed some surrounding land since then; the
  figures are never redistributed, only drawn on this geometry).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_belarus_oblasts.py`):
  - `geoBoundaries-BLR-ADM1.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/BLR/ADM1/ (1750 bytes, SHA-256 86905efafbede3ea7309a12061d6fa5b77abe118ce7d2f2eec2a4b306950f7b7)
  - `geoBoundaries-BLR-ADM1.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/BLR/ADM1/geoBoundaries-BLR-ADM1.geojson (368168 bytes, SHA-256 73f7d9bc7e745a2385a78f39d82bccca85fd7795ba483f296e3971a84b524f00)
- **Transform**: `pipeline/transform_boundaries_belarus_oblasts.py` -> `data/boundaries/BYOBL2005.*`
  (region_id = ISO 3166-2 code in geoBoundaries `shapeISO`).
