# CSO — Population and Migration Estimates: estimated population by region, April 2026 (Central Statistics Office, Ireland)

- **Publisher**: Central Statistics Office (CSO), Ireland — annual Population and Migration Estimates.
- **Table**: PEA04 — Estimated Population (Persons in April) (https://data.cso.ie/table/PEA04), last updated 2026-08-24T11:00:00.000Z.
- **API**: https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/PEA04/JSON-stat/2.0/en (PxStat REST API, JSON-stat 2.0, no key); the whole table saved as-is (years 2011-2026; sex; age
  groups; the State and the 8 regions).
- **Download date**: 2026-11-27
- **Licence**: https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ ("Statistical information on this website is accessible free of charge and licensed under Creative Commons Attribution (CC BY 4.0)"). Source to cite: Central Statistics Office, Population and Migration Estimates.
- **Reference date**: April 2026 (persons in April; newest year of the table).
- **File** (versioned): `PEA04.json` (45196 bytes, SHA-256 28f6b5035c2eee1e649d395a7c5ccb2451dcc0055e542c689097e596d068c10c).
- **Use** (`pipeline/download_cso_population.py`): total population of the State, its NUTS 3 regions and NUTS 2
  regions (sums), shown as the region's population (Phase 0c F2), never mixed with the map shares. The local
  electoral areas keep the Census 2022 population (SAPS, `eire/cso_saps2022`).
