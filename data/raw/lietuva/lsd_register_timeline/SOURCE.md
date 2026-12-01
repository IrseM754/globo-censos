# Statistics Lithuania (State Data Agency) — resident population at the beginning of the year, older years

- **API**: https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml (`/data/<dataflow>?startPeriod=<year>&endPeriod=<year>`), same dataflows and structures as
  `../lsd_register/SOURCE.md`.
- **Years**: 1 January of 2001, 2006, 2011, 2016, 2021; each year in its own folder (<year>/SOURCE.md).
- **Download date**: 2026-12-01
- **Licence**: not verified (as for the newest year): figures shown citing the source; raw files not versioned,
  regenerate with `pipeline/download_lsd_lithuania_register_timeline.py`.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
