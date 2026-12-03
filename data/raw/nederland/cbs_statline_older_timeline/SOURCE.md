# CBS StatLine — population by nationality, country of birth and migration background, 1 January 2000, 2001, 2006, 2011, 2016, 2021

- **Publisher**: Centraal Bureau voor de Statistiek (CBS), StatLine (OData API https://opendata.cbs.nl/ODataApi/odata, no key; observations from
  https://opendata.cbs.nl/ODataFeed/odata/<table>/TypedDataSet).
- **Tables** (discontinued long series; each year published in that year's municipalities):
  - 84727NED — Bevolking; geslacht, leeftijd, nationaliteit, regio, 1 januari; 1995-2022
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/84727NED/table).
    Selection: Geslacht = T001038 (men and women), Leeftijd = 10000 (all ages), column Bevolking_1.
    Perioden = 2000JJ00, 2001JJ00, 2006JJ00, 2011JJ00, 2016JJ00, 2021JJ00.
  - 70648ned — Bevolking op 1 januari; leeftijd, geboorteland en regio; 1996-2023
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/70648ned/table).
    Selection: Leeftijd = 10000 (all ages), column MannenEnVrouwen_1 (men and women).
    Perioden = 2000JJ00, 2001JJ00, 2006JJ00, 2011JJ00, 2016JJ00, 2021JJ00.
  - 37713 — Bevolking; leeftijd, migratieachtergrond, geslacht, regio, 1 jan. 1996-2020
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/37713/table).
    Selection: Leeftijd = 10000 (all ages), column MannenEnVrouwen_1 (men and women, all generations).
    Perioden = 2000JJ00, 2001JJ00, 2006JJ00, 2011JJ00, 2016JJ00.
  - Observations are saved as served with `$select=RegioS,<category dimension>,Perioden,<value column>`.
  - All regions (the Netherlands, parts of the country, provinces, COROP regions and the
    municipalities of each year).
  - 70739ned — Gebieden; overzicht vanaf 1830 (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/70739ned/table):
    dimension RegioS only (each municipality's dated notes on mergers, border changes and name/code changes).
  - 03743eng, 37325eng, 03742eng — CBS English editions with the same category codes (English labels only).
- **Download date**: 2026-12-03
- **Reference dates**: 1 January of each year; population registered in the municipal population registers
  (GBA, now BRP).
- **Licence**: CC BY 4.0 (CBS open data, https://www.cbs.nl/en-gb/about-us/website/copyright). Raw files versioned.
- **Concepts** (CBS, until 2022): *migratieachtergrond* (migration background) is the country of birth of the
  person if born abroad (first generation, with at least one parent born abroad), otherwise the mother's country of
  birth, or the father's if the mother was born in the Netherlands (second generation); persons whose parents were
  both born in the Netherlands have a Dutch background (*Nederlandse achtergrond*). It was replaced in 2022 by
  *herkomstland* (used by the current table 85458NED), whose rule differs for persons born abroad to two parents
  born in the Netherlands.
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 1 January 2000 = its first position, Q125; nationality
  2016 and 2021 added for Q112.2, replacing
  the provincial 85644NED rows of `../cbs_statline_timeline/`); transform_cbs_netherlands_timeline_older.py.
- **Files** (SHA-256):
  - `84727NED.Nationaliteit.json` — b4f8447b6430a9a9d427a903490a014e287ddf25daaa712c14cb80f5186fb61a
  - `84727NED.RegioS.json` — e286291eda8d9a058021d308f20b880ad85c0f52c5a9453602ebe8e2cfcaf37a
  - `84727NED.CategoryGroups.json` — 8a5451b0d506f91e7dbdfcd26362b9049636fdd849c2b22cd2d46e2e736c912b
  - `84727NED.2000.data.json` — dddbec0d582d272f8452378c2f7efb8b3e209619c99260943eb42bc5274b7da8
  - `84727NED.2001.data.json` — 32e68188b838d8d2eecc0282af82ab2acbe8404ffac89390208fda5bb39f5f1c
  - `84727NED.2006.data.json` — 448b538dc6dbb235cb46717d32b5dcc52f98d41938f2ab6a8ee18ee195b48e3a
  - `84727NED.2011.data.json` — 9ff30b4ae8a13d58d0a2cb3dc90d1c8f010dd176f948898ea013c64efffc00dc
  - `84727NED.2016.data.json` — 0fe4cd16f70ceb42397c3493666f86d974604767f4464312e27c2eff6d48bea8
  - `84727NED.2021.data.json` — a7322523bf72f7ff01118454f2854cac8c655a93811d11107815ee09131fed83
  - `70648ned.Geboorteland.json` — 5e48fb32616318deeda2cb1aafb542877fee1c990e1943eb002ae5a7686cd28d
  - `70648ned.RegioS.json` — c909a72525320428eb23940d36b856207d06fcada433aa086c42e4735e5b8d7d
  - `70648ned.CategoryGroups.json` — fdadbbba8154a073c0a15eb4c314e8926ae56ddf19e05e0c9bd54240ebf8abfa
  - `70648ned.2000.data.json` — 7c07f5713fae56736629201a927901e933b168c5e64ac2da16a3b6472ee3c3bc
  - `70648ned.2001.data.json` — fa787a0cb945837f7a46d8b757e56a853f759e67e5f316d5a78e7ab2f7f8d606
  - `70648ned.2006.data.json` — 6e64512291980a80bd3e4eebb5a207508062244aab034e4fe014d0861a34b05f
  - `70648ned.2011.data.json` — 99822ce5fc08658eeece0a6b322b57e50307e68bbcb4a7ad226a31e35c5bd6a7
  - `70648ned.2016.data.json` — 3ea229f69f508359c4f67c9d96523529790b66faccae60e5240d79c111d6f030
  - `70648ned.2021.data.json` — 50a0299956c43dd62c5da8abd54ad91a26d37a449113c7e017ff475b7b81d0e5
  - `37713.Migratieachtergrond.json` — fb83f40bd8fbde81c986b1a1f8e1f7783269217424d7a3a9b7b6edb79ef6bb33
  - `37713.RegioS.json` — e7b9855c1d74840fa87b66c3e782c447e39a81b3a04d977e11e86c4c1cc7d028
  - `37713.CategoryGroups.json` — 59ba35b421ed23f00870de991ae245f834e150a74aa91277c57e0e55bb06d303
  - `37713.2000.data.json` — 8a5cd63bff9104676467c7ca8acb208a8696e9631c67e8fba4f50ac9b5c46260
  - `37713.2001.data.json` — 32355da7ee3461e416bea1b5465385b9dd7fa34e1edc7ae8d189cf9198e2968b
  - `37713.2006.data.json` — 0ed482852992959015a05e6d290fa73d93df0c8a0748f8d103bbae234f551507
  - `37713.2011.data.json` — b2ba6977fe9bf052e2fc27526723f02262ac9e02134894270fba853b53070fcd
  - `37713.2016.data.json` — 307ba8795c41006ca0d04c30b1059092b62408a59c8316f6135ac369ad21832a
  - `70739ned.RegioS.json` — 3a0dcef16fbdfc9e0430dc06fa32373cca1f40994f6a1a0f0622d7719fda3b17
  - `03743eng.Nationality.json` — 3176dc40857cfb2d511fee26330a369310e0d64abff7ec51a75983c350cea03b
  - `37325eng.MigrationBackground.json` — 2fe3f19d759826ffac18eaf65f174f6672eb37437c2137cd85e733a6ea2876e5
  - `03742eng.CountryOfBirth.json` — 1856f2ee5d238b4deef81590f783c477e900e91ab7c3af33c49010d5d5f48bb1
