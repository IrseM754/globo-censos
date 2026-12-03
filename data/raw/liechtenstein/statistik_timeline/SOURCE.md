# Amt für Statistik Liechtenstein — year 2000 from the time-series sheets (timeline)

- **Publisher**: Amt für Statistik Liechtenstein (Office of Statistics of the Principality of Liechtenstein).
- **No file of its own**: the figures are read from the time-series sheets ("Zeitreihen") of two workbooks that
  other sources of the project already download (their SOURCE.md give URL and download date):
  - `../statistik_census2020/213.2020.01.1_02_bevoelkerungsstruktur-2020-tabellen.xlsx`
    (https://www.statistikportal.li/statistikportal/publications/213-bevoelkerungsstruktur/2020/01/1/213.2020.01.1_02_bevoelkerungsstruktur-2020-tabellen.xlsx,
    downloaded 2026-11-30 by `pipeline/download_li_census2020.py`; SHA-256 9806c70ccdb54e4b0bcb59794115d0cbc1e61b373890ade3fb4eaccc859b95af):
    sheets 2.152 "Bevölkerung nach Religion und Heimat seit 1990", 2.153 "Bevölkerung nach Hauptsprache und Heimat
    seit 1990" and 2.154 "Bevölkerung nach Wohnland bei Geburt und Wohngemeinde seit 1990", column / rows 2000.
  - `../statistik_bevoelkerungsstand/211.2025.03.1_01_bevoelkerungsstand-2025dez-tabellen.xlsx`
    (https://www.statistikportal.li/statistikportal/publications/211-bevoelkerungsstand/2025/03/1/211.2025.03.1_01_bevoelkerungsstand-2025dez-tabellen.xlsx,
    downloaded 2026-11-26 by `pipeline/download_li_statistik.py`; SHA-256 8c50345a5e69aa16d7a644333229acbf61a56f5c8f90877dd1b3236cdf2caa79):
    sheet 4.4 "Ständige Bevölkerung nach Nationalität seit 2000", row 2000.
- **Checked on**: 2026-12-03 (sheets read, partitions add up to the published totals).
- **Reference dates**: Population Census of **5 December 2000** (religion, main language, country of residence at
  birth; resident population 33 307) and population register of **31 December 2000** (citizenship groups; permanent
  population 32 863). Reference year 2000.
- **Licence**: CC BY 4.0 (sheet "Metadaten", "Nutzungsbedingungen", of both workbooks); source: Amt für Statistik
  Liechtenstein. The raw files are versioned in their own folders.
- **Not used**: the census volumes of 2000 (publication 111.2000, PDF only): their table pages use fonts without a
  Unicode map, so no text can be extracted (religion and language by municipality exist only there).
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform: `pipeline/transform_li_statistik_timeline.py`.
