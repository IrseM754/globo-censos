# KAS — Population and Housing Census 2024 (Kosovo Agency of Statistics)

- **API**: ASKdata PxWeb, https://askdata.rks-gov.net/api/v1/{en|sq|sr}/ASKdata/Census population/ (database "ASKdata", folder "Census population"); English (`en`), Albanian (`sq`)
  and Serbian (`sr`).
- **Download date**: 2026-11-19
- **Raw files not versioned** (no reuse licence found on ask.rks-gov.net / askdata.rks-gov.net; CLAUDE.md):
  regenerate with `pipeline/download_kas_kosovo.py`. Only aggregated figures are shown, citing KAS.
- **Licence**: not stated — to be confirmed with KAS (Phase 7 permission e-mails). Source cited as: Kosovo Agency of
  Statistics (KAS), Population and Housing Census 2024.
- **Reference year**: 2024 (census reference date 5 April 2024). The tables also carry the 2011 census, not used.
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with
  sex = total, every municipality and year; regenerate with `pipeline/download_kas_kosovo.py`):
  - `census2024_05.meta.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_05.px (1221 bytes, SHA-256 c8a0874860015219e0800b8092de041915bc11bfca8f71ba47529372066d5a82)
  - `census2024_05.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_05.px (POST, json-stat2) (5407 bytes, SHA-256 f1b2fccdb97caa23ea29a1c8b1b9932c9fff18c8cd62830d30bfd8e9e57d4d6f)
  - `census2024_05.meta.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_05.px (1248 bytes, SHA-256 943b5c88029f9a27fd8cb9407afe634e6d7b4c35280e8e105c68f2eba9825c56)
  - `census2024_05.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_05.px (POST, json-stat2) (5435 bytes, SHA-256 fa333f2983dd737c00e94c6614e95e814abf075e9bf1815537410218fbc52e69)
  - `census2024_05.meta.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_05.px (1241 bytes, SHA-256 e6ac5b824eff4eddaef065545244efb32ddabdf01921e26d3ea89fde73bdd632)
  - `census2024_05.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_05.px (POST, json-stat2) (5420 bytes, SHA-256 2f57295d18ed999a4c6f80b5c720b58af676dcc01933a987893f5e842ebccec9)
  - `census2024_63.meta.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_63.px (1239 bytes, SHA-256 b7ea712adc5e3500a878b84d3954696d963919a85f30d8783e5ff948af0ca50d)
  - `census2024_63.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_63.px (POST, json-stat2) (5418 bytes, SHA-256 28464020932bb1e19dc1d26353376d7a07276adf90255deb59fcf084eb380f56)
  - `census2024_63.meta.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_63.px (1263 bytes, SHA-256 dcf975e40711c4486e1d89dc541157dc73b21e17b0dc723537ea58126388c6fc)
  - `census2024_63.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_63.px (POST, json-stat2) (5446 bytes, SHA-256 adb30ba919db02d89375d10bb634b95547e476e366623e625f04298035715969)
  - `census2024_63.meta.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_63.px (1261 bytes, SHA-256 54f3b7ea45be09faa6700a82ceffa7cd02304a9b825e0104c04a8b7b94d48344)
  - `census2024_63.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_63.px (POST, json-stat2) (5431 bytes, SHA-256 64f788a6197497ff15455e17b515e8aa6f4d3e252c55f027a4fbee008f9da035)
  - `census2024_10.meta.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_10.px (1167 bytes, SHA-256 bdb0a93c905af51008a2727e5041edb2403f2f2828de615b96cbc4a83238f42f)
  - `census2024_10.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_10.px (POST, json-stat2) (4598 bytes, SHA-256 5b4b74c9fc2952ef86263344230d2ee837b74610b728f1a73aa736166a4b54b6)
  - `census2024_10.meta.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_10.px (1181 bytes, SHA-256 96d523207ccbd55da1be426ae9c894740694b2f129cf6eacfc8414236076ce6e)
  - `census2024_10.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_10.px (POST, json-stat2) (4625 bytes, SHA-256 40ff65c992edec69403c12043fa5347b31d0a1018dc3cc420e07a0db3a89ee95)
  - `census2024_10.meta.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_10.px (1171 bytes, SHA-256 c86044e87fb5e326c5915d66c198d169b50447a6bd421b973956f5def551db08)
  - `census2024_10.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_10.px (POST, json-stat2) (4608 bytes, SHA-256 db0dc424339bf37f3e7147096e4cfa2ce2183684bd5ace53e28f9c3e56963527)
  - `census2024_22.meta.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_22.px (1180 bytes, SHA-256 0f9217c2ce2563653f674867097ab058bcbfe8793cfb547fe878ae260cccb3bf)
  - `census2024_22.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_22.px (POST, json-stat2) (5380 bytes, SHA-256 423d2d82d706b3a8f941671158535104c5977a41c921480ba98552d41c81be5e)
  - `census2024_22.meta.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_22.px (1201 bytes, SHA-256 5cf69849f9a9fe409d7655ad383089b699f17f7d50f6b0a4b678d79e40b23ba9)
  - `census2024_22.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_22.px (POST, json-stat2) (5410 bytes, SHA-256 4b5f0120949040a359a08099bf240326aa8fb4a662fa01d21474185ee7915ea9)
  - `census2024_22.meta.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_22.px (1183 bytes, SHA-256 02591d39738204afb744a17b61e23b6710a1186dccedea49abf88609a36d5498)
  - `census2024_22.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_22.px (POST, json-stat2) (5394 bytes, SHA-256 6406dc8a5f5a992979fe12578ab207e486d29030f119de25b8719990beb5e6be)
  - `census2024_21.meta.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_21.px (1331 bytes, SHA-256 0e7b31073c1a0f037bbf553ad129991b60db6599aba5ff374db11fb1f8a9e597)
  - `census2024_21.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_21.px (POST, json-stat2) (5882 bytes, SHA-256 0e8ba22817e1e77767f157c209bed49d8b357b06952b8637903166932d9baa94)
  - `census2024_21.meta.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_21.px (1396 bytes, SHA-256 5e92bb6d4ebf279f8f46971f2d1ff36b29e50b98e7e6968f3d81e2f6bd0487a1)
  - `census2024_21.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_21.px (POST, json-stat2) (5953 bytes, SHA-256 d8a6a593210293fc1290dc52bb0bff8fb5e962b7c2168297d1efe044b026c2f4)
  - `census2024_21.meta.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_21.px (1339 bytes, SHA-256 6fbaf1616f24463f0636540def24476ec44e9fbb2741f6735bd965252827fdb3)
  - `census2024_21.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/census2024_21.px (POST, json-stat2) (5884 bytes, SHA-256 f1c35ff1951688bb38c02df886d508dfbc6dcb5b8cb1a828d32e134250204bed)
  - `tab11census.meta.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/tab11census.px (1286 bytes, SHA-256 02b57442035459b0b8faed572c188db6b06ec87491162b3ed21b018ecfe419a2)
  - `tab11census.en.json` — https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/tab11census.px (POST, json-stat2) (9606 bytes, SHA-256 21cfe81de69fe21cab8a47fe79f501164b7a963086904685901d24aac15bb67c)
  - `tab11census.meta.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/tab11census.px (1305 bytes, SHA-256 cf6478eda2ca18b65b2f78e38e948ad644c80f58c0836f68182c857907073112)
  - `tab11census.sq.json` — https://askdata.rks-gov.net/api/v1/sq/ASKdata/Census%20population/1_Demographic_Characteristics/tab11census.px (POST, json-stat2) (9623 bytes, SHA-256 a79605d0af629b18b94b6f6140b586afa4898d89647b5fccb60da27471d97eec)
  - `tab11census.meta.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/tab11census.px (1299 bytes, SHA-256 a90377bc2d2ace6e85a27e5e113eec2332893c83dc85deee51d098a0100435b2)
  - `tab11census.sr.json` — https://askdata.rks-gov.net/api/v1/sr/ASKdata/Census%20population/1_Demographic_Characteristics/tab11census.px (POST, json-stat2) (9611 bytes, SHA-256 72af71d305cd7c0ad5ffdd770747d8ee1b8aee81b6cbdd8ab61df41b153a6829)
- **Variables used** (transform: `pipeline/transform_kas_kosovo.py`):
  - census2024_05 ethnic affiliation -> `ethnicity` (enumerated population; census2024_63, "with estimation", is
    downloaded for reference and not used — see QUESTIONS.md)
  - census2024_10 religion -> `religion`
  - census2024_22 mother tongue -> `mother_tongue`
  - census2024_21 place of birth -> `place_of_birth` (finest published partition)
  - tab11census country of citizenship -> `citizenship`
- **Geography**: the tables give KOSOVA and its 38 municipalities. The KOSOVA row is used for NUTS0 XK and NUTS2 XK00
  (same territory in NUTS 2024). The 38 municipalities are drawn on the geoBoundaries ADM2 geometry
  (`data/raw/kosovo/geoboundaries_adm2/`, boundary version XKMUN2017; GISCO publishes no LAU geometry for Kosovo) and
  summed to the 7 NUTS3 regions with `data/boundaries/XKMUN2017.nuts2024.csv` (no official municipality -> NUTS3
  correspondence exists; assignment by largest area overlap, QUESTIONS.md Q18 = A).
