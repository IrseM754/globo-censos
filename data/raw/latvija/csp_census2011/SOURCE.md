# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — Population and Housing Census 2011

- **API**: PxWeb, https://data.stat.gov.lv/api/v1/{en|lv}/OSP_OD/tautassk/taut/tsk2011/TSG11-07.px; English (`en`) and Latvian (`lv`).
- **Table**: TSG11-07 "Resident population in statistical regions, cities under state jurisdiction and counties by
  sex, language mostly spoken at home and age group; on 1 March 2011". Extract: Latvia (LV), sex = total,
  age = total, number, every language (latvian, russian, belarusian, ukrainian, polish, lithuanian, other).
- **Download date**: 2026-11-19
- **Reference date**: 1 March 2011 (census). Shown as "census 2011" (QUESTIONS.md Q17.2 = A: country level only).
- **Licence**: no reuse licence found on the portal (QUESTIONS.md Q17). Shown citing the source: Official Statistics
  Portal of Latvia, Central Statistical Bureau, Population and Housing Census 2011. **Raw files not versioned**:
  regenerate with `pipeline/download_csp_latvia_census2011.py`.
- **Files**:
  - `TSG11-07.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_OD/tautassk/taut/tsk2011/TSG11-07.px (4886 bytes, SHA-256 49d28f9c73b2b66f1eaf0bef8f50495aa5f9edb8ce4537ad809d855eb43b5747)
  - `TSG11-07.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_OD/tautassk/taut/tsk2011/TSG11-07.px (POST, json-stat2) (3221 bytes, SHA-256 fcd79363b6f4048606a008d2a6c89a4c5aa76c0bfbfaf938f62bfce46fc585c1)
  - `TSG11-07.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_OD/tautassk/taut/tsk2011/TSG11-07.px (4998 bytes, SHA-256 5f617e4ee1fa7914f10dd8cf73451c92b8440830aa6b0c48f18123454257775d)
  - `TSG11-07.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_OD/tautassk/taut/tsk2011/TSG11-07.px (POST, json-stat2) (3382 bytes, SHA-256 3d5e923015f055527f52a5722f23490edb1ae6790c2014d9eb17eae2e2174f00)
- Transform: `pipeline/transform_csp_latvia_census2011.py` -> `language_at_home` at NUTS0 LV and NUTS2 LV00.
