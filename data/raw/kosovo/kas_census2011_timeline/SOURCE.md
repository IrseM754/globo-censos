# KAS — Population and Housing Census 2011, from the ASKdata census tables (Kosovo Agency of Statistics; timeline)

- **Files**: the same ASKdata PxWeb extracts as the 2024 census (`data/raw/kosovo/kas_census2024/`, see its
  SOURCE.md for URLs, download date 2026-11-19 and SHA-256): tables census2024_05 (ethnic affiliation),
  census2024_10 (religion), census2024_22 (mother tongue), census2024_21 (place of birth) and tab11census
  (citizenship) carry both census years, 2024 and 2011; this source uses the year item "2011". No separate download:
  regenerate with `pipeline/download_kas_kosovo.py`.
- **Licence**: not stated (as for 2024) — raw files not versioned; shown citing the source; permission to be
  requested before launch (Phase 7). Source cited as: Kosovo Agency of Statistics (KAS), Population and Housing
  Census 2011.
- **Reference date**: 1 April 2011 (census reference moment).
- **Coverage**: the census was not carried out in the four northern municipalities (Leposaviq, Zubin Potok, Zveqan and
  the northern part of Mitrovica), published by KAS without values; the Kosovo total is the total of the enumerated
  municipalities. Mitrovicë was split in 2013 (Mitrovicë e Veriut), so its 2011 figure is not shown on today's
  municipality, nor on the Mitrovica NUTS 3 region.
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_kas_kosovo_census2011_timeline.py`.
