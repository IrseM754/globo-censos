# Eurostat — cens_01nscbirth: Population by sex, age group and country of birth, 2001 census round (AT, BG, EL, IT, RO, SK)

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/cens_01nscbirth
- **Query**: {'format': 'JSON', 'lang': 'EN', 'age': 'TOTAL', 'sex': 'T', 'unit': 'PER', 'geo': ['AT', 'BG', 'EL', 'IT', 'RO', 'SK'], 'time': '2001'}
- **Download date**: 2026-12-05 (dataset last updated by Eurostat 2024-04-25T11:00:00+0200)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU). Raw file versioned.
- **Reference date**: the national census of the 2001 round (Eurostat's time label is 2001 for every country):
  Austria 15 May 2001, Bulgaria 1 March 2001, Greece 18 March 2001, Italy 21 October 2001, Slovakia 26 May 2001,
  Romania 18 March 2002 (its total, 21 680 974, is that of the 2002 census, `romania/ins_census2002_timeline`).
  Figures transmitted to Eurostat by the national statistical institutes, national level, whole population (age
  TOTAL, sex T). Eurostat flags the totals of Austria and Romania "d" (definition differs, see metadata).
- **File** (SHA-256): `cens_01nscbirth.json` — 063ed7189121056174225025894c53fe6af32e06e6ad0b56b73e1fb932e2182b
- **Use**: start of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_eurostat_cens01_birth_timeline.py`.
