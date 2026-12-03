# Geostat — 2002 First National General Population Census of Georgia: ethnicity and religion (timeline)

- **Publisher**: State Department of Statistics of Georgia (today the National Statistics Office of Georgia, Geostat),
  "საქართველოს მოსახლეობის 2002 წლის პირველი ეროვნული საყოველთაო აღწერის შედეგები", volumes I (2003) and II (2003).
  Archive folder: https://www.geostat.ge/ka/modules/categories/877 ("2002 General Population Census Results"; Georgian only, PDF only).
- **Reference date**: census of 17-24 January 2002 (permanent population; reference date 17 January 2002).
  Coverage: the territory under Georgian jurisdiction. In Abkhazia only the Kodori gorge (23 villages) was enumerated,
  in the former South Ossetian autonomous oblast only 19 villages of the Didi and Patara Liakhvi valleys and 83
  villages of Akhalgori district (volume II, introduction).
- **Download date**: 2026-12-03
- **Licence**: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): Geostat allows downloading, using, adapting, modifying, creating
  derivative works of and sharing its statistical data for any purpose without prior permission; users should
  indicate Geostat as the source. Files versioned.
- **Files** (each PDF also converted to `<name>.txt` with `pdftotext -table -enc UTF-8`, pdftotext version 4.00):
  - `vol1.pdf` — https://www.geostat.ge/media/44559/I-tomi.pdf (3853113 bytes, SHA-256 ef80478888abe4e93b625017ebf64f393d2292a0856f9256b57997f73c1e4dcf)
  - `vol2.pdf` — https://www.geostat.ge/media/44560/II-tomi-.pdf (922551 bytes, SHA-256 32addae54db9f99d5d618d96ba96f1c33948fc5301288701ce074b1235c91b59)
  - `census2014_release_en.pdf` — https://geostat.ge/media/22759/Census_release_ENG_2016.pdf (159430 bytes, SHA-256 d9c3f31b88465d13111db320d541d2df0c37d9f9a7b3a99357ab6613d759c106)
- **Tables used** (volume I; text layer in the AcadNusx font encoding, decoded by the transform):
  - table #22 (p. 113-116): permanent population by ethnicity — total and 10 groups ("of which") by region, city of
    republican subordination and district -> `culture/ethnicity` (residual = total − listed groups, shown as
    "Other ethnicities (not listed separately)")
  - table #29 (p. 133): population by religion by region -> `religion/religion`
  - Not used: table #23 (native language "of own ethnicity" vs other languages: not a distribution by mother tongue),
    table #27 (citizenship: Georgia only).
- **Other file**: `census2014_release_en.pdf` (Geostat, 2014 census main results, 2016): note that Tbilisi grew after
  2002 at the expense of rural areas of Mtskheta and Gardabani (Parliament resolution of 27 December 2006,
  https://www.matsne.gov.ge/ka/document/view/44278). Batumi took territory from Khelvachauri and Kobuleti in 2011
  (Parliament resolution 4757-Is of 14 June 2011, https://matsne.gov.ge/ka/document/view/45670). Used only to decide
  which 2002 units are not identical to today's units ("no data").
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_geostat_georgia_census2002_timeline.py`.
