# DZS — Census of Population, Households and Dwellings 2021: population by towns/municipalities (Croatian Bureau of Statistics)

- **URL**: https://podaci.dzs.hr/media/td3jvrbu/popis_2021-stanovnistvo_po_gradovima_opcinama.xlsx
  (linked from https://podaci.dzs.hr/en/statistics/population/census/)
- **Download date**: 2026-11-18
- **Licence**: the workbook states "Users are kindly requested to state the source"
  (Molimo korisnike da pri korištenju podataka navedu izvor). Source: Croatian Bureau of Statistics (DZS), Census 2021.
- **Reference year**: 2021 (census reference date 31 August 2021; final results published 22 September 2022).
- **Tables used** (sheets of the workbook; each has a Republic of Croatia row, one row per county and one per town/municipality):
  - `1.` Population by ethnicity (narodnost) -> variable `ethnicity`
  - `2.` Population by religion (vjera) -> variable `religion`
  - `3.` Population by citizenship (državljanstvo: Croatian / foreign / stateless / unknown) -> variable `citizenship`
  - `4.` Population by mother tongue (materinski jezik) -> variable `mother_tongue`
- **Labels**: bilingual as published (Croatian, then English); `category` keeps the Croatian label and
  `config/categories.yaml` takes the English label published by DZS.
- **Geography**: counties (županije, 20 + City of Zagreb) = NUTS 3 (NUTS2024 HR0xx); Republic = NUTS 0 (HR).
  Towns/municipalities (LAU) are in the file but not used yet (no LAU geometry).
- **File**: `popis_2021-stanovnistvo_po_gradovima_opcinama.xlsx` (18279747 bytes, SHA-256 c2b1cff240a19b5bfbf6dcb5e919a264284dfa444a326adae5517bf39b6d7d42; not versioned,
  regenerate with `pipeline/download_dzs_croatia.py`). Transform: `pipeline/transform_dzs_croatia.py`.
