# CSO — Population and Migration Estimates: estimated population by citizenship, April 2026 (Central Statistics Office, Ireland)

- **Publisher**: Central Statistics Office (CSO), Ireland — annual Population and Migration Estimates (product PME).
- **Table**: PEA25 — Estimated Population (https://data.cso.ie/table/PEA25), last updated 2026-08-24.
- **API**: https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/PEA25/JSON-stat/2.0/en (PxStat REST API, JSON-stat 2.0, no key).
- **Selection**: the whole table as published (years 2006-2026; both sexes, male, female; citizenship groups:
  "All Countries"; "EU14 excl Irl (countries in the EU pre 2004 excluding UK & Ireland)"; "EU15 to EU27 (accession countries joined post 2004)"; "United Kingdom"; "Ireland"; "All countries excluding Ireland,United Kingdom and EU272020"). Unit: **thousand persons**, one decimal.
- **Download date**: 2026-11-26
- **Reference date**: April 2026 (persons usually resident in the State in April; series from 2017 revised after
  Census 2022). The State only: no regional breakdown by citizenship in these estimates.
- **Licence**: https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ ("Statistical information on this website is accessible free of charge and licensed under Creative Commons Attribution (CC BY 4.0)"). Source to cite: Central Statistics Office, Population and Migration Estimates. Raw file
  versioned (small).
- **Files** (SHA-256):
  - `PEA25.json` — 04831cf65eee469ea98461ec02d38170e94b818a0c8941ba3cc4600e2c358693
- Transform: `pipeline/transform_cso_pea25.py`.
