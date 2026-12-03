# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — year-2000 figures

- **API**: PxWeb, https://data.stat.gov.lv/api/v1/{en|lv}/<database>/<table>; English (`en`) and Latvian (`lv`).
- **Tables** (time period 2000 only):
  - IRV010 "Usually resident population by citizenship at the beginning of year" (whole country, by country);
  - IRV050 "Population by country of birth at the beginning of year" (whole country, by country);
  - RIG030 "Population in regions, cities, municipalities, towns, rural territories (based on the boundaries in
    force at the beginning of 2026), neighbourhoods and densely populated areas by citizenship (experimental
    statistics)", indicator Number;
  - RIG040 the same by ethnicity (experimental statistics), indicator Number;
  - TSK00-106 "Population by mother tongue and more widespread language skills" (Population and Housing Census
    2000, archive database OSP_OD).
- **Download date**: 2026-12-03
- **Reference date**: the notes inside the IRV010 and IRV050 files state "Population and Housing Census data on
  31.03.2000." for the year 2000; TSK00-106 belongs to the folder "Population and Housing Census 2000" of the
  portal. RIG030 and RIG040 are labelled by CSP as experimental statistics in the boundaries of 2026.
- **Licence**: no reuse licence found on the portal (QUESTIONS.md Q17). Shown citing the source: Official Statistics
  Portal of Latvia, Central Statistical Bureau. **Raw files not versioned**: regenerate with
  `pipeline/download_csp_latvia_y2000_timeline.py`.
- **Files**:
  - `IRV010.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/IRV010 (4211 bytes, SHA-256 abbcb132286c79d158598497d4759f191e547ba71fb7ab73189a410f0e1fbacb)
  - `IRV010.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/IRV010 (POST, json-stat2) (10833 bytes, SHA-256 17209c97a4e9f292d62997e0b8c66d1491bb3d8ac18a9e3e8bf5149ab692e54b)
  - `IRV010.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/IRV010 (4164 bytes, SHA-256 1ad6661800bf38c0d86fa1532f1edffc1746c2d64254313a69946f5e72998eef)
  - `IRV010.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/IRV010 (POST, json-stat2) (10913 bytes, SHA-256 0604b1831decebd9546ec01d37f0a5e07da1db81b56639a7b46da974b891d753)
  - `IRV050.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/IRV050 (2522 bytes, SHA-256 5e97b954c77b4b765e71ab0fa88a778f50a19b366b919351d6fcd36f3025fd94)
  - `IRV050.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/IRV050 (POST, json-stat2) (6708 bytes, SHA-256 1d42031a7af9181061ac1bced56d9edef610a5d19c28aabe3c5d3badb3d39b10)
  - `IRV050.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/IRV050 (2692 bytes, SHA-256 3c5e474ecb08ffa7b6f67932729ba179bbbf00b319b65afa0f1012675a04f8fe)
  - `IRV050.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/IRV050 (POST, json-stat2) (6997 bytes, SHA-256 b181aac415d0d72412c34fa2cdfcd0d5afec4f51b2c9fe9d00925f7057de7155)
  - `RIG030.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/RIG030 (73185 bytes, SHA-256 229b851689849cfa9cea3b26a3707083cac4f7fcf02e26d5711447cb8493e1f1)
  - `RIG030.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/RIG030 (POST, json-stat2) (180400 bytes, SHA-256 6cb864dd4c603ef40214996270608fce0a25724be3bfe9aad07d9e1e64922ca8)
  - `RIG030.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/RIG030 (69174 bytes, SHA-256 ed51a596c4ee44781e70f917c517ed5205017d4c21f808437d1895f46d5baae1)
  - `RIG030.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/RIG030 (POST, json-stat2) (176677 bytes, SHA-256 645c665c0e4201c9fe9f65aa98a4630245acc0cf5eae993cb868a7a66b9ccccd)
  - `RIG040.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRE/RIG040 (73626 bytes, SHA-256 dd26f326795e59a52000f0258ad1cf4b904d44ad460632c1b7ff83974dcca2a1)
  - `RIG040.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRE/RIG040 (POST, json-stat2) (778755 bytes, SHA-256 782657b83acc03565713fc18996d7a1c7324c8017b0f1eabb2ef2fb9ddc8b2c7)
  - `RIG040.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRE/RIG040 (69568 bytes, SHA-256 31985f5b6f027a00badcc1ac8cb244fd7e02f9157808354c86d02e92f6b8ac57)
  - `RIG040.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRE/RIG040 (POST, json-stat2) (774899 bytes, SHA-256 15e6da599cef2b3af66d82a57d119280d13e4c716e0dc47762178467233294b9)
  - `TSK00-106.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_OD/tautassk/taut/tsk2000/TSK00-106.px (1455 bytes, SHA-256 7ace192bb7eee28b1e7d4871fb4513ea2537748b0b3bfb11a52a6e7da8cc5e50)
  - `TSK00-106.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_OD/tautassk/taut/tsk2000/TSK00-106.px (POST, json-stat2) (4991 bytes, SHA-256 029bce115a74fef304934c8bcf8f309b4c1ee2b25689d2aa6f5aab26ea695a87)
  - `TSK00-106.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_OD/tautassk/taut/tsk2000/TSK00-106.px (1257 bytes, SHA-256 4cbd88b3d3d16955e0c0d859c8e195221a2d384c99c46c9bdf1a3718690aa7a3)
  - `TSK00-106.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_OD/tautassk/taut/tsk2000/TSK00-106.px (POST, json-stat2) (4781 bytes, SHA-256 0c9a222fe3a2b59b81d45d377971077979d43a3f08d3f46d2b70929f5af6406a)
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_csp_latvia_y2000_timeline.py`.
