# Statistics Lithuania (State Data Agency) — resident population by ethnicity, 1989

- **API**: https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml (SDMX 2.1), dataflow `S3R167_M3010215_1` ("Resident population at the beginning of the year by ethnicity",
  indicator S3R167), `/data/S3R167_M3010215_1?startPeriod=1989&endPeriod=1989`, and its data structure `M3010215_1`.
- **Reference year**: 1989 (the period code of the observations; the dataflow publishes the years 1989,
  2001, 2011, 2021 and the recent years; its description is "Ethnicity (1979 - 2026)"). The files do not say in
  words that the 1989 figure is the census of that year, so the project labels it only by its year. Whole country.
- **Download date**: 2026-12-03
- **Licence**: not verified (as for the other Statistics Lithuania sources): figures shown citing the source; raw
  files not versioned, regenerate with `pipeline/download_lsd_lithuania_ethnicity1989_timeline.py`.
- **Files**:
  - `M3010215_1.structure.xml` (22651 bytes) — a43c224319c917f93babb12ef1347a5438bed2d8e1c62c0b3ba059288bf36da1
  - `S3R167_M3010215_1.data.xml` (5542 bytes) — ca868a78eb071ae186fd9434369d3057c1a0418e9c5ce37e02b75ae075148336
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_lsd_lithuania_ethnicity1989_timeline.py`.
