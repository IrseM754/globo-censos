# CBS StatLine — 85644NED, older years (Netherlands and provinces)

- **Table**: 85644NED — Bevolking; geslacht, leeftijd, nationaliteit en regio, 1 januari
  (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/85644NED/table)
- **API**: https://opendata.cbs.nl/ODataFeed/odata/85644NED/TypedDataSet (OData, no key)
- **Selection**: Geslacht = T001038 (men and women), Leeftijd = 10000 (all ages), Perioden = 2016JJ00, 2021JJ00;
  RegioS = NL01 (Nederland) and PV20-PV31 (the 12 provinces).
- **Download date**: 2026-12-01
- **Licence**: CBS, CC BY 4.0 (as `../cbs_statline/SOURCE.md`). Raw files versioned.
- **Reference dates**: population on 1 January of each year, municipal population registers (BRP).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Category codes and labels: `../cbs_statline/`.
  Since Q112.2 transform_cbs_netherlands_timeline.py keeps only the regions and years that
  `../cbs_statline_older_timeline/` (84727NED, every municipality) does not cover (currently Groningen and
  Friesland, 2016).
- **Files** (SHA-256):
  - `85644NED.2016.data.json` — 013f0406a087054f0d32489f5fbe5b88ff6ed46e1eb5d14161b34156f00b5ecd
  - `85644NED.2021.data.json` — 55e32eae9cc40d6b3675b88fb0e1a54b20ab41957850550dd1ab5cc66f12544f
