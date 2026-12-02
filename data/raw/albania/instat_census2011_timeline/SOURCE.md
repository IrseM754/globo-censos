# INSTAT — Population and Housing Census 2011, prefecture level data (Institute of Statistics, Albania; timeline)

- **Database**: INSTAT PX-Web, Census 2011 → Prefecture level data (folder `START__Census2011__Census_Prefecture`):
  https://databaza.instat.gov.al:8083/pxweb/en/DST/START__Census2011__Census_Prefecture/<table>/
  (JSON API disabled; tables downloaded through the web form, all values selected, as JSON-stat:
  `pipeline/download_instat_albania_census2011_timeline.py`)
- **Download date**: 2026-12-02
- **Licence**: not clear, as for the 2023 census (see data/raw/albania/instat_census2023/SOURCE.md): shown citing
  the source; **raw files not versioned**; permission to be requested before launch (Phase 7). Source: INSTAT,
  Population and Housing Census 2011.
- **Reference date**: 1 October 2011 (census moment). Ethnic and cultural affiliation and religious affiliation
  were voluntary questions; the tables publish "Prefer not to answer" and "Not relevant/not stated".
- **Tables** (`<table>.<lang>.json`, `en` English labels, `sq` Albanian labels; same codes):
  - `Census_P_1112.en.json`: 1.1.12 Resident population by ethnic and cultural affiliation 2011 (by prefecture) (2701 bytes, SHA-256 f97cede272710cf45739fcf8a89cc6217714a7027d4dc946259a98db971e947e)
  - `Census_P_1112.sq.json`: 1.1.12 Resident population by ethnic and cultural affiliation 2011 (by prefecture) (2742 bytes, SHA-256 3b796a32710446d75f5174fcb02a7a6a653d2059c83b4046fef4fa8b9f8254b4)
  - `Census_P_1113.en.json`: 1.1.13 Resident population by religion affiliation 2011 (by prefecture) (2967 bytes, SHA-256 526accd9863118c40e51d6e927d313710cae4983b3804a5336a26f34d99ba5ac)
  - `Census_P_1113.sq.json`: 1.1.13 Resident population by religion affiliation 2011 (by prefecture) (3016 bytes, SHA-256 210601ca60fd12c674eb7239ea399b335be13fe4034d9df9de78ee3bd19b4670)
  - `CENSUS_P_1114.en.json`: 1.1.14 Resident population by mother tongue 2011 (by prefecture) (2479 bytes, SHA-256 ea9cfc8adab7a898537ad26b784310a56b251941ef95689c1983a76016b7dded)
  - `CENSUS_P_1114.sq.json`: 1.1.14 Resident population by mother tongue 2011 (by prefecture) (2504 bytes, SHA-256 c9624081621596473b8eac0ab2ee9d1acf78dbdfdc4775b57ac4bb8d895dca58)
  - `CENSUS_P_1111.en.json`: 1.1.11 Resident population by citizenship and sex 2011 (by prefecture) (3963 bytes, SHA-256 7d1bc9db0ee1e78819a5ae236ff926c2800e320a5ff9efd611f871ec06075a52)
  - `CENSUS_P_1111.sq.json`: 1.1.11 Resident population by citizenship and sex 2011 (by prefecture) (4002 bytes, SHA-256 9d84f8efb3b4853ff6562734a324df6b2825fe925990e2f27de236e50692c217)
  - `CENSUS_P_1103.en.json`: 1.1.3 Resident population by sex, age group and country of birth 2011 (by prefecture) (9429 bytes, SHA-256 a23d15f21e4753a65eaf965dd7313501264fba7a7275a32855ef4ba3f49146fb)
  - `CENSUS_P_1103.sq.json`: 1.1.3 Resident population by sex, age group and country of birth 2011 (by prefecture) (9448 bytes, SHA-256 4212f79fa587948a4ae9ec7df0edf596db895f12c7968ee6b3b070dd3f105d4f)
- **Geography**: the 12 prefectures (qarqe) = NUTS 3 (NUTS2024 AL011–AL035). The 2015 territorial reform merged the
  communes into 61 municipalities inside the prefectures; no change of prefecture boundaries is recorded
  (Statoids, "Counties of Albania", https://www.statoids.com/ual.html, checked 2026-12-02).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_instat_albania_census2011_timeline.py`.
