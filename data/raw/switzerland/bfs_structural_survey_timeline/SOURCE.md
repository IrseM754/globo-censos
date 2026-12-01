# FSO — Structural Survey: main languages and religious affiliation by major region and canton, older years

- **Files**: the same workbooks as the newest year, `../bfs_structural_survey/{languages,religion}.{d,f}.xlsx`
  (FSO T 01.08.01.02 and T 01.08.02.02, one sheet per year since 2010; URLs, download date and SHA-256 in
  `../bfs_structural_survey/SOURCE.md`). No separate download.
- **Licence**: FSO terms of use, code OPEN-BY ("Open use. Must provide the source").
- **Years used**: the sheets 2016 and 2021 (years of `config/timeline.yaml`); 2011 is left out because its
  published cantons do not add up to their major region (see `pipeline/transform_bfs_switzerland_se_timeline.py`).
- **Survey**: sample survey of the permanent resident population aged 15 or over in private households (weighted
  extrapolations), as described in `../bfs_structural_survey/SOURCE.md`.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
