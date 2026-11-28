# Permission requests (Phase 7)

Draft e-mails asking the statistical offices whose reuse terms are restrictive or unclear for permission
to show their figures on the public map and to redistribute their raw files. **The project owner reviews
and sends them**; the agent never sends e-mails.

Until an answer arrives, these sources are shown citing the source and their raw files are **not**
versioned (they are regenerated with each `pipeline/download_*.py` script; see `.gitignore`).

| Draft | Institution | Data | Related question |
|---|---|---|---|
| [asarb-usa.md](asarb-usa.md) | ASARB (United States) | 2020 U.S. Religion Census | Q7 |
| [monstat-montenegro.md](monstat-montenegro.md) | MONSTAT (Montenegro) | Census 2023 | Q14 |
| [sso-north-macedonia.md](sso-north-macedonia.md) | SSO (North Macedonia) | Census 2021 | Q15 |
| [bhas-bosnia-herzegovina.md](bhas-bosnia-herzegovina.md) | BHAS (Bosnia and Herzegovina) | Census 2013 | — |
| [csp-latvia.md](csp-latvia.md) | CSP (Latvia) | Register 2026, Census 2011 | Q17 |
| [instat-albania.md](instat-albania.md) | INSTAT (Albania) | Census 2023 | — |
| [kas-kosovo.md](kas-kosovo.md) | KAS (Kosovo) | Census 2024 | Q18 |
| [nsi-bulgaria.md](nsi-bulgaria.md) | NSI (Bulgaria) | Census 2021 | — |
| [ins-romania.md](ins-romania.md) | INS (Romania) | Census 2021 | Q20 |
| [imsee-monaco.md](imsee-monaco.md) | IMSEE (Monaco) | Census 2025 (nationality, population) | Q42 |

Recipients are not filled in: except for MONSTAT (address noted in QUESTIONS.md Q14), each draft points
to the institution's website, where the current contact address should be checked before sending.
Placeholders in square brackets (project name, URLs, intended use, sender) depend on decisions still open
(Q9 public title, deployment platform, repository).

When an answer arrives: record it in the source's `SOURCE.md` (licence line), and if redistribution is
allowed, remove the source's lines from `.gitignore` and commit the raw files.
