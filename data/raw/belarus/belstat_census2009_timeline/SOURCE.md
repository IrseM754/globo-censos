# Belstat — Population Census of the Republic of Belarus 2009: nationality and language by oblast (timeline)

- **Publisher**: National Statistical Committee of the Republic of Belarus (Belstat, Национальный статистический
  комитет Республики Беларусь).
- **Results page**: http://belstat.gov.by/homep/ru/perepic/2009/itogi1.php («Перепись населения - 2009», statistical publications; archived copy
  <https://web.archive.org/web/20120501000000/http://belstat.gov.by/homep/ru/perepic/2009/itogi1.php>). The old census pages were replaced by the new belstat.gov.by site; the old paths now
  redirect to its home page.
- **Files** (RAR archives holding one PDF each, Russian with English headings; official URL, archive URL and how
  each was obtained in the last run):
  - `census_2009_vol3.rar` — Volume III «Национальный состав населения Республики Беларусь» (Перепись населения 2009, Minsk 2011; one PDF inside). Official URL <http://belstat.gov.by/homep/ru/perepic/2009/publications/census_2009_vol3.rar>; archive URL <https://web.archive.org/web/20111103030412id_/http://belstat.gov.by/homep/ru/perepic/2009/publications/census_2009_vol3.rar>; 1972776 bytes, SHA-256 e300d433b282fe39579fe2e7adf8570d60583e5a3c664e76299f6a6ccb2646f2; obtained from the Internet Archive capture https://web.archive.org/web/20111103030412id_/http://belstat.gov.by/homep/ru/perepic/2009/publications/census_2009_vol3.rar (SHA-1 GQ2S6MV7ZFJE4EOGO5BBAZHFGAIQ5TDU = Archive digest of the official URL)
  - `bul_republic.rar` — Statistical bulletin «Общая численность населения, его состав по возрасту, полу, состоянию в браке, уровню образования, национальностям, языку и источникам средств к существованию», Республика Беларусь (one PDF inside). Official URL <http://belstat.gov.by/homep/ru/perepic/2009/publications/bul_republic.rar>; archive URL <https://web.archive.org/web/20100917234113id_/http://belstat.gov.by/homep/ru/perepic/2009/publications/bul_republic.rar>; 161681 bytes, SHA-256 212ffc1b58662eef253c751cdb8e0fd9735625ca1b0c3a70dcaf7cbb72db9c67; obtained from the Internet Archive capture https://web.archive.org/web/20100917234113id_/http://belstat.gov.by/homep/ru/perepic/2009/publications/bul_republic.rar (SHA-1 H2GD3PAPYGXR6A77FO5EMPAJLECV4IYJ = Archive digest of the official URL)
- **Tables used**:
  - `census_2009_vol3.rar` → «Национальный состав населения Республики Беларусь.pdf» (Volume III, Minsk 2011):
    - table 1.1 «Национальный состав населения Республики Беларусь» (page 7) — persons, all population, total and
      the 20 most numerous nationalities, Republic, 6 oblasts and Minsk city, 2009;
    - table 1.2 «Динамика национального состава населения Республики Беларусь, областей и г.Минска» (pages 8-23,
      one page of counts per territory) — the same nationalities in the censuses of 1959, 1970, 1979, 1989, 1999
      and 2009; the 1999 column (permanent population) is used.
  - `bul_republic.rar` → «Бюллетень_Республика.pdf», page 25 «Распределение населения Республики Беларусь,
    областей и г.Минска по владению белорусским и русским языками» — persons, all population: total,
    Belarusian / Russian as mother tongue («родного языка»), as the language usually spoken at home («языка, на
    котором обычно разговаривают дома») and as another language spoken fluently (not used).
- **Not published by oblast**: citizenship (Volume III table 6.1 is for the Republic only; there is no
  country-level geometry for Belarus) and languages other than Belarusian and Russian.
- **Download date**: 2026-12-02
- **How**: the old Belstat census pages no longer exist and the Belstat servers reset every connection from the
  machine running the pipeline, so the script falls back to the Internet Archive capture of the official URL (raw
  bytes) and accepts any copy only if its SHA-1 equals the content digest recorded by the Archive for that URL
  (the same digest in every capture).
- **Licence**: the Belstat site states «Информация, размещенная на сайте, является общедоступной. При ее
  использовании ссылка на источник обязательна» (publicly available information; citing the source is
  mandatory). Shown citing "Belstat, Population Census of the Republic of Belarus 2009". Archives not versioned
  (regenerate with `pipeline/download_belstat_belarus_census2009_timeline.py`).
- **Reference date**: 14 October 2009 (moment of the count, «по состоянию на 14 октября 2009 года», Volume III
  methodological notes); permanent population. 1999 figures: the 1999 census as republished in table 1.2,
  permanent population (Volume III methodological notes).
- **Notes from Volume III** (methodological notes): nationality recorded as stated by the respondent
  (self-identification; children's by their parents); mother tongue = the language the respondent considers
  native (if in doubt, the first language learned in early childhood); language spoken at home = the language
  used in the family or in daily life; in some tables the total is not the sum of the items because of
  non-response; the 2009 coding list has 170 nationalities and 159 languages.
- Transform: `pipeline/transform_belstat_belarus_census2009_timeline.py` (text extracted with xpdf
  `pdftotext -table`, archives opened with 7-Zip).
