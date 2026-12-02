# Destatis / Statistische Ämter des Bundes und der Länder — Zensus 2011 by area (Zensusdatenbank, timeline)

- **Publisher**: Statistische Ämter des Bundes und der Länder (Zensus 2011), represented by the Statistisches
  Bundesamt (Destatis); Zensusdatenbank https://ergebnisse.zensus2022.de/datenbank/online/ (statistics 1000X "Bevölkerung kompakt
  (Gebietsstand 09.05.2011)" and 1000A "Bevölkerung kompakt", which also holds Zensus 2011 results recast to the
  territory of 15 May 2022).
- **Access**: the public JSON service of the database's web application (https://ergebnisse.zensus2022.de/proxy/api/rest), anonymously, as the web page
  itself uses it: `GET tables/<code>/structure`, then `POST tables/<code>/download/ffcsv/<de|en>` with the table's
  default layout, changed only in the regional variable of the second column block, the selected reference day and
  the value functions (counts only). Answer: a ZIP with the flat CSV ("ffcsv"), saved unchanged.
- **Tables**:
  - `1000X-1012` Personen: Geburtsländer — regional variables GEOLK1; reference day 9 May 2011
  - `1000X-1019` Personen: Staatsangehörigkeit (Länder) — regional variables GEOLK1; reference day 9 May 2011
  - `1000A-1018` Personen: Religion — regional variables GEOLK4, GEOGM4; reference day 9 May 2011
  - `1000A-1020` Personen: Staatsangehörigkeit (Gruppen) — regional variables GEOLK4, GEOGM4; reference day 9 May 2011
  - `1000A-1014` Personen: Geburtsland (Gruppen) — regional variables GEOLK4, GEOGM4; reference day 9 May 2011
- **Regional variables**: GEODL1 Deutschland (in every file; includes members of the armed forces, police and
  foreign service working abroad and their families, so it is larger than the sum of the Länder); GEOLK1
  "Landkreise u. krsfr. Städte (Stand 09.05.11)" (412 units); GEOLK4 "Landkreise u. krsfr. Städte (Stand
  15.05.22)" (400 units); GEOGM4 "Gemeinden (Gebietsstand 15.05.2022)" (10 786 units).
- **Reference date**: 9 May 2011 (Zensus 2011 reference day).
- **Confidentiality**: the database applies the cell-key method: counts are slightly perturbed, so the items of a
  table do not necessarily add up to the published totals; the official population counts ("Insgesamt") are
  unperturbed. "-" = exactly zero or adjusted to zero; "." = unknown or secret; "()" = limited reliability.
- **Download date**: 2026-12-02
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (https://www.govdata.de/dl-de/by-2-0);
  "© Statistische Ämter des Bundes und der Länder, Deutschland, 2026".
- **Files** (versioned):
  - `1000X-1012_GEOLK1.zip` — 1000X-1012, GEODL1 + GEOLK1, de (1515137 bytes, SHA-256 131ff6c3e6fd8d1a76a37f982b6a3c56b906200a1f9d160bcf5b1c40e21eb3c0)
  - `1000X-1012_GEOBL1_en.zip` — 1000X-1012, GEODL1 + GEOBL1, en (40821 bytes, SHA-256 7767d1adfd48e92b58b222c7ac191ab2716d6b2f2c5ebac5991db37978eba266)
  - `1000X-1019_GEOLK1.zip` — 1000X-1019, GEODL1 + GEOLK1, de (1552066 bytes, SHA-256 ed68764d94873380ecca819d073306a65f35d5711fce08830a7eb095432d4dca)
  - `1000X-1019_GEOBL1_en.zip` — 1000X-1019, GEODL1 + GEOBL1, en (42178 bytes, SHA-256 b22d58ec479b386598cc679fb101d671134813cf9c1b941896f2d0aa7d4fc62a)
  - `1000A-1018_GEOLK4.zip` — 1000A-1018, GEODL1 + GEOLK4, de (27493 bytes, SHA-256 86d0e614e7c6c74defe3b1912e8b2c51295edfed98057b9d0148c75ac51a57e4)
  - `1000A-1018_GEOGM4.zip` — 1000A-1018, GEODL1 + GEOGM4, de (873440 bytes, SHA-256 b0767a300454baab01d0504cce882111d68decb1defd6bea4631d0dea6551fdf)
  - `1000A-1018_GEOBL1_en.zip` — 1000A-1018, GEODL1 + GEOBL1, en (1364 bytes, SHA-256 845d2b49a42063e028848296378ed1d9290e72e16a92ce66555377a71480e98a)
  - `1000A-1020_GEOLK4.zip` — 1000A-1020, GEODL1 + GEOLK4, de (51190 bytes, SHA-256 fe4ddfbfbf90039b926046b29ae84629160b15b12193190137c3f991b8f383f1)
  - `1000A-1020_GEOGM4.zip` — 1000A-1020, GEODL1 + GEOGM4, de (1670099 bytes, SHA-256 18f4dfbc8f04f45a3cd3aa1dc44dd947cc28e566644fe71b4bc42143b18d3a3a)
  - `1000A-1020_GEOBL1_en.zip` — 1000A-1020, GEODL1 + GEOBL1, en (2023 bytes, SHA-256 87e29e703e63844c14b4aecd3f94ab6bf4e6d4ff4763962c8a872c6053038d7b)
  - `1000A-1014_GEOLK4.zip` — 1000A-1014, GEODL1 + GEOLK4, de (51506 bytes, SHA-256 e7a24c16499e324805edc475bec548e0316b3ae029c03f72c6dd527f6fbca1ff)
  - `1000A-1014_GEOGM4.zip` — 1000A-1014, GEODL1 + GEOGM4, de (1701432 bytes, SHA-256 52125c0f4973f88b8c29cfff769899d2d00cbe3393e119faf9ab688e516103ea)
  - `1000A-1014_GEOBL1_en.zip` — 1000A-1014, GEODL1 + GEOBL1, en (2055 bytes, SHA-256 38367b009042d55ff5dc652216a9774feef108c5ac56b8a8b7192ebc1e619bdf)
- **Reproduce**: `pipeline/download_destatis_germany_zensus2011_timeline.py`; transform:
  `pipeline/transform_destatis_germany_zensus2011_timeline.py` (QUESTIONS.md Q84).
