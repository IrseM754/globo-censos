# Statistics Lithuania (State Data Agency) — resident population at the beginning of the year by municipality

- **API**: SDMX 2.1 REST web service of the Official Statistics Portal, https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml:
  `/datastructure/LSD/M3010202?references=children` (structure and codelists) and
  `/data/S3R167_M3010202?startPeriod=2025` (SDMX-ML 2.1 generic data).
- **Dataflow**: S3R167_M3010202, indicator S3R167 "Resident population at the beginning of the year" by sex, age and
  municipality (country, 2 NUTS 2 regions, 10 counties, 60 municipalities); last update 2026-05-07.
- **Download date**: 2026-11-27
- **Reference date**: 1 January 2026 (newest year); sex "Males and females", age total.
- **Licence**: not verified — the terms page is on the portal, not reachable from scripts. Figures are shown citing
  the source: State Data Agency (Statistics Lithuania), Official Statistics Portal. **Raw files not versioned**
  (CLAUDE.md): regenerate with `pipeline/download_lsd_population.py`.
- **Files**:
  - `S3R167_M3010202.structure.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/datastructure/LSD/M3010202?references=children (54449 bytes, SHA-256 e4dcd6f9a2383b59309898a2b69f8cb3550f81b7b2bfa939ae4e286574f92a01)
  - `S3R167_M3010202.data.xml` — https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml/data/S3R167_M3010202?startPeriod=2025 (15374157 bytes, SHA-256 e40cb0e3e801aaed39db678acd32750dbebd3a568665328fde0192fc17931c47)
- **Use**: total population of Lithuania, its NUTS 2 regions, counties (NUTS 3) and municipalities (LAU 2024), shown
  as the region's population (Phase 0c F2), never mixed with the map shares.
