# Statistics Estonia — Population and Housing Censuses 2000 and 2011 (comparative data, RLV tables)

- **API**: Statistics Estonia PxWeb, https://andmed.stat.ee/api/v1/{en|et}/stat/<table>.PX; English (`en`) and Estonian (`et`).
- **Download date**: 2026-12-02
- **Licence**: Creative Commons BY-SA 4.0 — "Statistics Estonia's open data can be shared under Creative Commons (CC)
  licence BY-SA 4.0" (statement on https://andmed.stat.ee/en/stat). Source cited as: Statistics Estonia, Population
  and Housing Censuses 2000 and 2011 (comparative data). Derived data are shared under the same licence.
- **Reference dates**: census moment 31 March 2000 (2000 census) and 31 December 2011 (2011 census).
- **Geography**: the comparative tables give the 2000 and 2011 figures in today's administrative division (after the
  2017 administrative reform): NUTS 3 2021 regions, the 15 counties and the 79 municipalities.
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with sex,
  age group and dwelling = total and years 2000/2011 only; regenerate with
  `pipeline/download_stat_estonia_census_timeline.py`):
  - RLV452: religion (persons aged 15 and over), by administrative unit, 2000 and 2011
  - RLV801: ethnic nationality (4 items), by county, 2011
  - RLV428: ethnic nationality, whole country, 2000 and 2011
  - RLV431: mother tongue, whole country, 2000 and 2011
  - RLV421: citizenship, whole country, 2000 and 2011
  - RLV501: country of birth, whole country, 2000 and 2011
- **Files**:
  - `RLV452.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV452.PX (5379 bytes, SHA-256 aeff579c219644b2506b26f0628a25a2d6e21b02569462904d45e7b5656a1ba9)
  - `RLV452.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV452.PX (POST, json-stat2) (17717 bytes, SHA-256 28d5b2dfe6c72e78c23581684744bf7594d20a8758c149e3407ae39921e10e9c)
  - `RLV452.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV452.PX (4347 bytes, SHA-256 4867918f398ff943b973a6ef0cf91eb9ee6cfeb1fdd15d0c302b6b3c8b8a7286)
  - `RLV452.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV452.PX (POST, json-stat2) (16666 bytes, SHA-256 4a68a0c473e3bde532dadbb278cc98b3860ac57139dd9b5a7d63e742929fc085)
  - `RLV801.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV801.px (2439 bytes, SHA-256 cde9431b65fc81af9b66fef5dbb9b65ed5895221681f21d89237c70d71bb7590)
  - `RLV801.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV801.px (POST, json-stat2) (2997 bytes, SHA-256 22afce8598ccf87a5b7f76996a21c8f75c6b3b2092841463291efc725c9d04be)
  - `RLV801.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV801.px (2295 bytes, SHA-256 0b8d2a2bfe271bf313ccee5793fc1f29ae5266cbd75ab208d3853696cb420986)
  - `RLV801.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV801.px (POST, json-stat2) (2940 bytes, SHA-256 dc298837df4ee296386f00075b80dfd851604cc9c3a252f3408e1d4e8a3c20e6)
  - `RLV428.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV428.px (4012 bytes, SHA-256 a54538ee6973dc548f667af93ea3ae36fd2b08255526500acbc917528ec2f0c1)
  - `RLV428.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV428.px (POST, json-stat2) (7407 bytes, SHA-256 dbcdb784d3ccbd8e4431ad33421c28b611ac652dfc13f5904322c5dab91575a0)
  - `RLV428.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV428.px (4219 bytes, SHA-256 fcbbcad6846f6efa648696bee758be4f5d34a37dcf2593c085295e8cd0ec0449)
  - `RLV428.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV428.px (POST, json-stat2) (7609 bytes, SHA-256 97cd01805f93a014bde97aa550862a767512a8c82d6d757abfa55d9a53e8d438)
  - `RLV431.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV431.px (4955 bytes, SHA-256 e16bc318cda781f934afc91621da6cb09c87a210fd00f53c214caac6053efe0a)
  - `RLV431.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV431.px (POST, json-stat2) (8814 bytes, SHA-256 acd4ffa0dfad56b3b1b7be52a6ab2c8da920ed9f7bfccb422af17dc56d03e631)
  - `RLV431.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV431.px (4812 bytes, SHA-256 409b5584e6b459d5a627784ce8ee573d5ee405c022957977f2bf2846fb83ab0c)
  - `RLV431.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV431.px (POST, json-stat2) (8666 bytes, SHA-256 77a7702b240b2f75290f6a375d8d853fd42df265112dd8ad63bd02363468010e)
  - `RLV421.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV421.px (3934 bytes, SHA-256 14a8a72c83eda631e67bcb1d951787734304cc9f81c07f38bc704d632b3e39f6)
  - `RLV421.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV421.px (POST, json-stat2) (8521 bytes, SHA-256 3f667f202233b9d611f39c9179867a77c86536e95bcfea8fa394d47bfd69f487)
  - `RLV421.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV421.px (3836 bytes, SHA-256 aea5bd3e614c943697c96478d1eef175a38e726d0b9302ddd38fbe8366a89f84)
  - `RLV421.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV421.px (POST, json-stat2) (8418 bytes, SHA-256 48f15e43dc17561d26c2146871a1e596b70176ebc84a0e04a025721b6cc03af8)
  - `RLV501.meta.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV501.PX (4563 bytes, SHA-256 57f0db53750d80ee70036dfd34014fe28ce1ba9930d9c361824f1eeab0a81891)
  - `RLV501.en.json` — https://andmed.stat.ee/api/v1/en/stat/RLV501.PX (POST, json-stat2) (7655 bytes, SHA-256 c0ae1a7e9bf35249b42655407d935fae35fb5890a064ce4c58082e30f8282011)
  - `RLV501.meta.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV501.PX (4335 bytes, SHA-256 c0d7e2156a066780f06746c7a68f6f146188de586f3059e197637c67e72484f8)
  - `RLV501.et.json` — https://andmed.stat.ee/api/v1/et/stat/RLV501.PX (POST, json-stat2) (7422 bytes, SHA-256 3a7f01a54e488d758bba51ac0c7f4adf624a3e40357cb63acd768e1614e15a18)
- **Use**: older census figures for the timeline (QUESTIONS.md Q84); transform:
  `pipeline/transform_stat_estonia_census_timeline.py`.
