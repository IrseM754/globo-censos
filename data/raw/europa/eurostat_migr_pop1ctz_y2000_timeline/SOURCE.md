# Eurostat — migr_pop1ctz: Population on 1 January by age group, sex and citizenship, 1 January 2000 (IT, PT, MT, HU, IE, SE, SI)

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/migr_pop1ctz
- **Query**: {'format': 'JSON', 'lang': 'EN', 'age': 'TOTAL', 'sex': 'T', 'unit': 'NR', 'geo': ['IT', 'PT', 'MT', 'HU', 'IE', 'SE', 'SI'], 'time': '2000'}
- **Download date**: 2026-12-03 (dataset last updated by Eurostat 2026-11-26T23:00:00+0100)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU). Raw file versioned.
- **Reference date**: 1 January 2000; figures transmitted to Eurostat by the national statistical institutes,
  national level only, whole population (age TOTAL, sex T).
- **Countries**: Italy and Portugal (every citizenship published), Malta (only the nationals and the foreign citizens as a whole are published for 2000), Hungary, Ireland, Sweden and Slovenia (the published groups are used: nationals, foreign citizens and stateless, unknown).
- **File** (SHA-256): `migr_pop1ctz.json` — 156d8df17839f1fd53d1806c2f1c592ff8233351555437a5ce9496ee29feefce
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_eurostat_migr_pop_y2000_timeline.py`.
