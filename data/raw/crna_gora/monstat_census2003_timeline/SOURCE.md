# MONSTAT — Census of Population, Households and Dwellings 2003: ethnicity, religion, mother tongue (timeline)


- **Raw files not versioned** (QUESTIONS.md Q14 = B, pending Q119.1 on MONSTAT's CC BY 4.0 terms): regenerate with `pipeline/download_monstat_montenegro_census2003_timeline.py`.

- **Publisher**: Statistical Office of Montenegro (MONSTAT; in 2003 "Zavod za statistiku Republike Crne Gore").
- **Page**: https://www.monstat.org/eng/page.php?id=184&page_id=184 ("Population census 2003"; it links the publication `Popis01a.zip`, the other books of the series
  are in the same folder https://www.monstat.org/userfiles/file/popis03/).
- **Download date**: 2026-12-03
- **Licence**: MONSTAT terms of use (https://www.monstat.org/eng/page.php?id=2242&pageid=1, read on 2026-12-03): statistical data and publications on the MONSTAT
  website "may be freely used, reproduced, adapted and further distributed by anyone", citing MONSTAT as the source
  (Article 51 of the Law on Official Statistics); unless otherwise stated the content is available under
  Creative Commons Attribution 4.0 International (CC BY 4.0). Cited as: Statistical Office of Montenegro (MONSTAT),
  Census of Population, Households and Dwellings 2003.
- **Reference date**: 31 October 2003 (census moment; permanent population); municipalities as of 1 January 2003 (21).
- **Tables used** (only the row "Republika Crna Gora" / "Република Црна Гора", as for the 2011 and 2023 censuses):
  - Book 1, "Stanovništvo prema nacionalnoj ili etničkoj pripadnosti - Pregled za Republiku Crnu Goru i opštine" /
    "Population by national or ethnic affiliation - Review for Republic of Montenegro and municipalities", parts 1-2
    (counts, pages 12-15; the % version, pages 16-19, is used as a check);
  - Book 3, table 1 "Становништво према вјероисповјести" (population by religion) and table 2 "Становништво према
    матерњем језику" (population by mother tongue), pages 8-11.
- **Files** (zip as published; PDF extracted from it; text = `pdftotext -layout -enc UTF-8`, pdftotext version 4.00):
  - `Popis01a.zip` — Book 1 "Population - National or ethnic affiliation - Data by settlements and municipalities" (bilingual, Podgorica, September 2004); https://www.monstat.org/userfiles/file/popis03/Popis01a.zip (1436725 bytes, SHA-256 2c967651d8ffb6c6f940831278c9536fd484a5b6a40d82dc5f5a02fc4e0784ea)
  - `Popis01a.pdf` — extracted from `Popis01a.zip` (1610987 bytes, SHA-256 2b65b3cb760e6adca61d2fd6e5fdf80606f7a7f10acb8ae16474ef477dba15a1)
  - `Popis01a.txt` — text of `Popis01a.pdf` (592710 bytes, SHA-256 f9d45b08f2a9c3c73d0b02fee2c04d5c92dd3a5b04d1e261c642b9503c4d31ca)
  - `Popis03.zip` — Book 3 "Population - Religion, mother tongue and national or ethnic affiliation by age and sex - Data by municipalities" (Montenegrin Cyrillic, Podgorica, November 2004); https://www.monstat.org/userfiles/file/popis03/Popis03.zip (700963 bytes, SHA-256 9444879335f72565e53e36de974a69acf68d4467b089225d0283fb3b3a876f8c)
  - `knjiga3SVE.pdf` — extracted from `Popis03.zip` (919814 bytes, SHA-256 6949414ad089b967ff76498877a17eb13b5d9f2505e5bbe8ab44150da2c2ba4f)
  - `knjiga3SVE.txt` — text of `knjiga3SVE.pdf` (401347 bytes, SHA-256 afb7d1da2651d0047d92540f30f5e84015edc11e284e889a2b4d271fc079d71e)
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_monstat_montenegro_census2003_timeline.py`.
