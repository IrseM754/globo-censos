# Geostat — 2024 General Population Census of Georgia: country of birth and country of citizenship

- **Publisher**: National Statistics Office of Georgia (Geostat).
- **Page**: https://www.geostat.ge/en/modules/categories/914/international-migration ("2024 Population Census of Georgia results", international migration; Georgian edition:
  https://www.geostat.ge/ka/modules/categories/914/gare-migratsia).
- **Reference date**: 14 November 2024 (census moment, "as of November 14, 2024" in every table). The census did not
  cover the occupied territories (Abkhazia and the Tskhinvali region / South Ossetia): "Does not include occupied
  territories of Georgia".
- **Download date**: 2026-11-28
- **Licence**: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for
  any purpose, citing "Source: National Statistics Office of Georgia (Geostat)".
- **Tables** (English `.en` and Georgian `.ka` editions; **whole of Georgia only**, rows = categories, columns =
  total and 5-year age groups, by sex; the map uses the "Both sexes" block, column "Total"):
  - table 1 — population of Georgia by country of birth (Georgia; foreign countries, of which ten countries and
    "Other"; not stated);
  - table 2 — population of Georgia by country of citizenship (Georgia; foreign countries, of which ten countries
    and "Other"; dual citizenship; stateless; not stated).
- **Files** (versioned):
  - `1_country_of_birth.en.xlsx` — https://geostat.ge/media/80642/1.-Population-by-country-of-birth%2C-5-year-age-groups-and-sex.xlsx (17284 bytes, SHA-256 d8f134eb42b80ea91c1fc3d0ad60e40fa1f87c71efc1843e779f315e4288d4f9)
  - `2_country_of_citizenship.en.xlsx` — https://geostat.ge/media/80646/2.-Population-by-country-of-citizenship%2C-5-year-age-groups-and-sex.xlsx (18129 bytes, SHA-256 a8e8ec1c06494543273005b4a843efd64494a50466e9942b7b4162f03c2cf7dd)
  - `1_country_of_birth.ka.xlsx` — https://geostat.ge/media/80641/1.-%E1%83%9B%E1%83%9D%E1%83%A1%E1%83%90%E1%83%AE%E1%83%9A%E1%83%94%E1%83%9D%E1%83%91%E1%83%90-%E1%83%93%E1%83%90%E1%83%91%E1%83%90%E1%83%93%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%A5%E1%83%95%E1%83%94%E1%83%A7%E1%83%9C%E1%83%98%E1%83%A1%2C-5-%E1%83%AC%E1%83%9A%E1%83%98%E1%83%90%E1%83%9C%E1%83%98-%E1%83%90%E1%83%A1%E1%83%90%E1%83%99%E1%83%9D%E1%83%91%E1%83%A0%E1%83%98%E1%83%95%E1%83%98-%E1%83%AF%E1%83%92%E1%83%A3%E1%83%A4%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%93%E1%83%90-%E1%83%A1%E1%83%A5%E1%83%94%E1%83%A1%E1%83%98%E1%83%A1-%E1%83%9B%E1%83%98%E1%83%AE%E1%83%94%E1%83%93%E1%83%95%E1%83%98%E1%83%97.xlsx (17429 bytes, SHA-256 5fee8ffaa813b05fbcd8b5fa3d176a25fed2799955b109adde03a4eb8efacf17)
  - `2_country_of_citizenship.ka.xlsx` — https://geostat.ge/media/80643/2.-%E1%83%9B%E1%83%9D%E1%83%A1%E1%83%90%E1%83%AE%E1%83%9A%E1%83%94%E1%83%9D%E1%83%91%E1%83%90-%E1%83%9B%E1%83%9D%E1%83%A5%E1%83%90%E1%83%9A%E1%83%90%E1%83%A5%E1%83%94%E1%83%9D%E1%83%91%E1%83%98%E1%83%A1-%E1%83%A5%E1%83%95%E1%83%94%E1%83%A7%E1%83%9C%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%93%E1%83%90-5-%E1%83%AC%E1%83%9A%E1%83%98%E1%83%90%E1%83%9C%E1%83%98-%E1%83%90%E1%83%A1%E1%83%90%E1%83%99%E1%83%9D%E1%83%91%E1%83%A0%E1%83%98%E1%83%95%E1%83%98-%E1%83%AF%E1%83%92%E1%83%A3%E1%83%A4%E1%83%94%E1%83%91%E1%83%98%E1%83%A1-%E1%83%9B%E1%83%98%E1%83%AE%E1%83%94%E1%83%93%E1%83%95%E1%83%98%E1%83%97.xlsx (18179 bytes, SHA-256 9ad72ef94faed0208baaabf2523705dbe09239e9b277a102f5ac0f0eea2950ad)
- **Transform**: `pipeline/transform_geostat_georgia_migration.py` -> `data/processed/georgia_geostat_census2024_migration.csv`
  (geometry: `data/boundaries/GEADM2024.*`, the enumerated territory at the country level).
