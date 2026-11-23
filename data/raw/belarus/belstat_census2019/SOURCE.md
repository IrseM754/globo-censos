# Belstat — Population Census of the Republic of Belarus 2019: nationality and language by oblast

- **Publisher**: National Statistical Committee of the Republic of Belarus (Belstat, Национальный статистический
  комитет Республики Беларусь).
- **Results page**: https://www.belstat.gov.by/ofitsialnaya-statistika/makroekonomika-i-okruzhayushchaya-sreda/perepis-naseleniya/perepis-naseleniya-2019/itogi-perepisi-naseleniya-respubliki-belarus-2019-goda/ ("Итоги переписи населения Республики Беларусь 2019 года").
- **Files** (statistical bulletins, Russian; official URL, bulletin page and how each was obtained in the last run):
  - `471b4693ab545e3c40d206338ff4ec9e.pdf` <https://www.belstat.gov.by/upload/iblock/471/471b4693ab545e3c40d206338ff4ec9e.pdf> (bulletin page https://www.belstat.gov.by/ofitsialnaya-statistika/publications/izdania/public_bulletin/index_17853/; 1868562 bytes, SHA-256 832521510c038b2e272354d659e19334c1375a59cb0278624c348703944ab187); Internet Archive capture https://web.archive.org/web/20261009045625id_/https://www.belstat.gov.by/upload/iblock/471/471b4693ab545e3c40d206338ff4ec9e.pdf (SHA-1 IHYZN3BMVP6YRVKMKGFUX2KPUMILEL6N = Archive digest of the official URL)
  - `df5842f32b1b8a711043f8f54856f5c8.pdf` <https://www.belstat.gov.by/upload/iblock/df5/df5842f32b1b8a711043f8f54856f5c8.pdf> (bulletin page https://www.belstat.gov.by/ofitsialnaya-statistika/publications/izdania/public_bulletin/index_18089/; 853489 bytes, SHA-256 cc7fa34bafb7456f8bf66bebb38e62333391f0fdbc67460858ff77af27eb5ed7); Internet Archive capture https://web.archive.org/web/20261103190016id_/https://www.belstat.gov.by/upload/iblock/df5/df5842f32b1b8a711043f8f54856f5c8.pdf (SHA-1 LMIEE5YWSTL25WRNHG4T3C5G5OPVC525 = Archive digest of the official URL)
- **Tables used**:
  - `df5842f32b1b8a711043f8f54856f5c8.pdf` («Национальный состав населения Республики Беларусь»), page 7:
    «Национальный состав населения Республики Беларусь в разрезе областей и г.Минска» — persons, all population,
    total and the 29 most numerous nationalities («из них:»), Republic, 6 oblasts and Minsk city.
  - `471b4693ab545e3c40d206338ff4ec9e.pdf` («Общая численность населения ... по Республике Беларусь»), page 44:
    «Распределение населения по использованию белорусского и русского языков по областям и г.Минску» —
    persons, all population: total, Belarusian / Russian as mother tongue («родного языка») and as the language
    usually spoken at home («языка, на котором обычно разговаривают дома»).
- **Download date**: 2026-11-23
- **How**: the Belstat servers reset every connection from the machine running the pipeline (2026-11-23), so the
  script falls back to the Internet Archive capture of the same official URL (raw bytes) and accepts it only if
  its SHA-1 equals the content digest recorded by the Archive for that URL in all its captures from 2020 to
  November 2026 (the same file Belstat has served unchanged since the bulletins were published in 2020).
- **Licence**: the Belstat site states «Информация, размещенная на сайте, является общедоступной. При ее
  использовании ссылка на источник обязательна» (publicly available information; citing the source is
  mandatory). Shown citing "Belstat, Population Census of the Republic of Belarus 2019". PDFs not versioned
  (regenerate with `pipeline/download_belstat_belarus.py`).
- **Reference date**: 4 October 2019 (census day); permanently resident population.
- **Notes from the bulletins** (methodological explanations): nationality and language were recorded as stated by
  the respondent (self-identification; children's by their parents); in some tables the total is not the sum of
  the items because of non-response; only the most numerous nationalities are listed.
- Transform: `pipeline/transform_belstat_belarus.py` (text extracted with xpdf `pdftotext -table`).
