# CBS (Statistics Netherlands) — population by nationality and by country of birth / origin, 1 January 2026

- **Publisher**: Centraal Bureau voor de Statistiek (CBS), StatLine.
- **Tables** (OData: https://opendata.cbs.nl/ODataApi/odata/<table>, observations from https://opendata.cbs.nl/ODataFeed/odata/<table>/TypedDataSet):
  - 85644NED — Bevolking; geslacht, leeftijd, nationaliteit en regio, 1 januari
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/85644NED/table)
  - 85458NED — Bevolking; herkomstland, geboorteland, leeftijd, regio, 1 januari
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/85458NED/table)
  - 85510ENG, 85384ENG — English editions of the national tables (same codes), for the English labels only.
- **Selection**: Geslacht = T001038 (men and women), Leeftijd = 10000 (all ages), Perioden = 2026JJ00; all regions.
- **Download date**: 2026-11-26
- **Reference date**: 1 January 2026 (newest period of both tables on the download date).
- **Universe**: population registered in the municipal personal records database (BRP) on 1 January.
- **Licence**: CC BY 4.0 (CBS open data, https://www.cbs.nl/en-gb/about-us/website/copyright).
- **Concepts** (CBS): *herkomstland* (country of origin) is the person's own country of birth if born abroad,
  otherwise the mother's, or else the father's country of birth if born abroad; for persons born abroad it is
  therefore their country of birth.
- **Files** (SHA-256):
  - `85644NED.Nationaliteit.json` — 304525ed8815bd0a52e8499e15a857b225f3af8d9e5629ac0605a74ed7b1f3f0
  - `85644NED.RegioS.json` — a7e5421e2ce4322a6085b81228b29e9f1ff06b9b26d492a672d66d8836022e86
  - `85510ENG.Nationality.json` — 932b1f72b18cbf26dca76891462267b17770cff79d73f3160e3ba8909730ce3b
  - `85644NED.data.json` — dda14ebab4c6e5fab9d0531462604368a99c164fa490f19d1fa2191240ac1fb5
  - `85458NED.Herkomstland.json` — 551a6535e9ddac60d0f3f6cfb05688b9936fc13ae5c4d3f5dba55edacd2ad329
  - `85458NED.Geboorteland.json` — c99a7457ce2a991dea4658aa867862b033e8a0ead638fdb3de95f977230544cf
  - `85458NED.RegioS.json` — ff882ad8794ce9ab109386c513c26e743ffd09f3f80758ea267eb2b4cc4447cd
  - `85384ENG.CountryOfOrigin.json` — aeda7826f1d447570c49f066334f1201e387e5120e6ccd8ec6aef266af7b0b80
  - `85384ENG.CountryOfBirth.json` — a571e165a50c5198580f618efa24420355b63418b58547e0985d8068b96bf055
  - `85458NED.data.json` — d688682e9275aa2e4f109de70fc2343ee49299c5345ada783e1d53e55f52e633
