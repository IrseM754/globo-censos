# Estonian counties (EHAK maakonnad) — official boundaries

- **Data owner**: Estonian Land Board (Maa-amet; now Maa- ja Ruumiamet), administrative and settlement division
  (EHAK). Layer abstract: "Eesti maakondade piiride ruumikujud kehtiva seisuga, uuendatakse iga päev. Andmeid
  haldab Maa-amet." (current county boundaries, updated daily, managed by the Land Board). Metadata record:
  https://metadata.geoportaal.ee/geonetwork/srv/api/records/maaamet_haldus_asustus
- **Service**: OGC WFS of the Estonian Ministry of Climate (Kliimaministeerium), layer `ehak:maakondade_piirid`:
  https://gsavalik.envir.ee/geoserver/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=ehak:maakondade_piirid&outputFormat=application/json&srsName=EPSG:4326
- **Download date**: 2026-11-18
- **Licence**: CC BY 4.0 — service statement: data without layer-specific terms are published under
  https://creativecommons.org/licenses/by/4.0/ citing the Ministry of Climate as the source; derived works should
  cite the data owner (Estonian Land Board).
- **Reference**: county boundaries in force on the download date. Every one of the 15 county versions began between
  2013 and 2017 (`vers_algus`) and has not ended (`vers_lopp` empty), so they are the boundaries in force on the
  2021 census moment (31 December 2021). The transform checks this.
- **File**: `maakondade_piirid.geojson` (22967888 bytes, SHA-256 8e3fee7b7c0d9164441e8a6035d3c687a9686b831db29abfc16ca4624f6e9844). Not versioned (size); regenerate with
  `pipeline/download_boundaries_estonia_counties.py`.
- **Transform**: `pipeline/transform_boundaries_estonia_counties.py` -> `data/boundaries/EHAK2017.*`.
