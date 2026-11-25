# Statistics Isle of Man — 2021 Isle of Man Census reports (PDF)

- **Publisher**: Statistics Isle of Man, Cabinet Office, Isle of Man Government.
- **Landing page**: "Census and population" on gov.im (Statistics Isle of Man).
- **Files** (downloaded 2026-11-24 **by hand**: the project owner clicked "Save" in the Claude desktop app's
  built-in browser, because gov.im answers scripted clients with "Request Rejected"):

| File | URL | Bytes | SHA-256 |
|---|---|---|---|
| `2021-01-27-census-report-part-i-final-2.pdf` | https://www.gov.im/media/documents/cabinet-office/statistics-isle-of-man/2021-01-27-census-report-part-i-final-2.pdf | 1,691,173 | `b47688130db7e44157f371719506f4267f9b38dd792dd68951807c64e98ba6c5` |
| `2021-isle-of-man-census-report-part-ii11052022.pdf` | https://www.gov.im/media/documents/cabinet-office/statistics-isle-of-man/2021-isle-of-man-census-report-part-ii11052022.pdf | 482,408 | `1f2b2d5f760b1c26984c80580c8a37267f8df7ca737f46d682829c988f0123f4` |

  Both hashes match the ones read through the built-in browser on 2026-11-24 (QUESTIONS.md, Q46).
- **Reference date**: Census night 30/31 May 2021 (resident population 84,069).
- **Licence**: not yet verified. Until it is, the PDFs are **not versioned** (see `.gitignore`); cite
  "Statistics Isle of Man, 2021 Isle of Man Census".
- **Refreshing**: no download script is possible (gov.im rejects scripted downloads); repeat the manual
  download and check the hashes.
- **Transform**: `pipeline/transform_isle_of_man_census2021.py` (part 1, Tables 2.6, 2.7, 2.10, 2.11 and 2.12; the
  Isle of Man is drawn as one unit, because these tables exist only for the whole island) ->
  `data/processed/isle_of_man_census2021.csv`. Part 2 (methodology and questionnaire) is kept for reference.
