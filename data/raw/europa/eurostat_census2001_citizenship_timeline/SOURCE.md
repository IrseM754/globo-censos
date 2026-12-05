# Eurostat — cens_01nsctz: Population by sex, age group and country of citizenship, 2001 census round (BG, RO)

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/cens_01nsctz
- **Query**: {'format': 'JSON', 'lang': 'EN', 'age': 'TOTAL', 'sex': 'T', 'unit': 'PER', 'geo': ['BG', 'RO'], 'time': '2001'}
- **Download date**: 2026-12-05 (dataset last updated by Eurostat 2024-04-25T11:00:00+0200)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU). Raw file versioned.
- **Reference date**: the national census of the 2001 round (Eurostat's time label is 2001 for every country):
  Austria 15 May 2001, Bulgaria 1 March 2001, Greece 18 March 2001, Italy 21 October 2001, Slovakia 26 May 2001,
  Romania 18 March 2002 (its total, 21 680 974, is that of the 2002 census, `romania/ins_census2002_timeline`).
  Figures transmitted to Eurostat by the national statistical institutes, national level, whole population (age
  TOTAL, sex T). Eurostat flags the totals of Austria and Romania "d" (definition differs, see metadata).
- **File** (SHA-256): `cens_01nsctz.json` — 9d22153bff24d055c3c3f58c3cb98ac836d5b81257f93166ce9a074b7a3a1de8
- **Use**: start of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_eurostat_cens01_citizenship_timeline.py`.
