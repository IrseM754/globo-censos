# GISCO — Local Administrative Units (LAU) 2024

- **URL**: https://gisco-services.ec.europa.eu/distribution/v2/lau/geojson/LAU_RG_01M_2024_4326.geojson
- **Dataset page**: https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/local-administrative-units
- **Download date**: 2026-11-18
- **Licence**: Eurostat/GISCO — free reuse with acknowledgement of the source ("© EuroGeographics for the administrative boundaries"); see the dataset page.
- **Reference date**: LAU 2024 (situation on 1 January 2024).
- **Resolution**: 1:1 million (`01M`), the only resolution GISCO publishes for LAU.
- **Content**: one polygon per LAU (municipality/commune) for EU, EFTA and some candidate countries (includes AL, MK, RS; not ME, BA, XK). `GISCO_ID` = `<country>_<national LAU code>`.
- **CRS**: EPSG:4326 (lon/lat).
- **Not versioned** (~150 MB): regenerate with `pipeline/download_boundaries_gisco_lau.py`.
