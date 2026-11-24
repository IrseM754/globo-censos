# Greenland municipalities and National Park — geoBoundaries gbOpen GRL ADM1

- **Publisher**: geoBoundaries (William & Mary geoLab), gbOpen release, boundary `GRL-ADM1-42512837`
  (6 units, year represented 2020, built Dec 12, 2023).
- **Origin of the geometry**: GeoBoundaries, Wikipedia (en.wikipedia.org/wiki/Qeqertalik#/media/File); source data update Thu Jan 19 07:31:04 2023.
- **API record**: https://www.geoboundaries.org/api/current/gbOpen/GRL/ADM1/
- **Geometry file**: https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/GRL/ADM1/geoBoundaries-GRL-ADM1.geojson
- **Download date**: 2026-11-24
- **Licence**: Creative Commons Attribution-ShareAlike 3.0 Unported as stated by geoBoundaries (Creative Commons Attribution-ShareAlike 3.0 Germany; licence source: creativecommons.org/licenses/by-sa/3.0/de/legalcode).
  Attribution "geoBoundaries (Wikipedia)" is required; derived geometry is shared under the same licence.
- **Why this source**: GISCO does not cover Greenland and Statistics Greenland publishes no downloadable boundaries;
  PROGRESS.md Phase 0b R5 allows geoBoundaries, citing its origin, where there is no official geometry.
- **Caveat**: the boundaries represent 2020 (the five municipalities in force since 2018 and the
  National Park). Statistics Greenland's "Outside municipalities" (National Park and Pituffik) is drawn on the
  National Park polygon; Pituffik, an enclave inside Avannaata, is not a separate polygon here (QUESTIONS.md Q37).
- **Files** (not versioned; regenerate with `pipeline/download_boundaries_greenland_municipalities.py`):
  - `geoBoundaries-GRL-ADM1.meta.json` — https://www.geoboundaries.org/api/current/gbOpen/GRL/ADM1/ (1795 bytes, SHA-256 a17c47099b3b937dfa5c3cb63582a5d9e6d86acba13ad21776ef272eeccff6f7)
  - `geoBoundaries-GRL-ADM1.geojson` — https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/GRL/ADM1/geoBoundaries-GRL-ADM1.geojson (1758212 bytes, SHA-256 a3132d9511f99c11a70aa40969567e29aa6f12d347117286025f87c6cdde86b0)
- **Transform**: `pipeline/transform_boundaries_greenland_municipalities.py` -> `data/boundaries/GLMUN2018.*`.
