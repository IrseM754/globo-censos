# BHAS — Census of Population, Households and Dwellings in Bosnia and Herzegovina 2013, Book 2 (ethnicity, religion, mother tongue)

- **URL**: https://www.popis.gov.ba/popis2013/doc/Knjiga2/BOS/<table>.xlsx (Bosnian/English version; listed at https://www.popis.gov.ba/popis2013/knjige.php?id=2)
- **Download date**: 2026-11-18
- **Licence**: not stated on the download page; to be checked before publication (Agency for Statistics of Bosnia and Herzegovina, BHAS).
- **Raw files not versioned** (licence not stated; CLAUDE.md "Año y procedencia"). There is no download script yet (pending with the Bosnia task); until then, get the files from the URL above. Earlier commits of this repository still contain them.
- **Reference year**: 2013 (results published 2016).
- **Tables**: K2_T1_B (ethnicity, detailed classification), K2_T2_B / K2_T2-1_B (ethnicity by entity/canton / by municipality),
  K2_T5_B / K2_T5-1_B (religion), K2_T6_B / K2_T6-1_B (mother tongue). Labels bilingual (Bosnian / English); also published in Croatian and Serbian versions.
- **Geography**: BiH, entities (FBiH, RS, Brčko District = NUTS2 BA01-BA03), cantons (FBiH), municipalities/cities.
- **Note**: downloaded by hand with curl in a night session; a reproducible `pipeline/download_bhas.py` is still to be written.
