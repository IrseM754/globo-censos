# FSO — Federal Population Census 2000 (Eidgenössische Volkszählung 2000) by commune (Federal Statistical Office, Switzerland)

- **API**: https://www.pxweb.bfs.admin.ch/api/v1/de/<table>/<table>.px (PxWeb, JSON-stat 2.0)
- **Tables**: `px-x-4003000000_122` (Wohnbevölkerung 2000 nach Wohnsitztyp, Kanton / Bezirk / Gemeinde und
  Religion) -> `religion.partNN.json`; `px-x-4003000000_123` (... Staatsangehörigkeit (Kategorie) und Hauptsprache) ->
  `language.partNN.json`; `px-x-4003000000_181` (... Staatsangehörigkeit (Kategorie), Geschlecht und Geburtsort; sex
  fixed to its total) -> `birthplace.partNN.json`. Type of residence fixed to "Wirtschaftlicher Wohnsitz" (economic residence); all regions
  (Switzerland, cantons, districts, communes of 5 December 2000) and all categories; split by region into parts of at most 80 000 cells.
- **Commune mutations**: https://www.agvchapp.bfs.admin.ch/api/communes/mutations?startPeriod=06-12-2000&endPeriod=31-12-2023&includeTerritoryExchange=true (FSO historicised commune register, CSV) -> `mutations.csv`.
- **Download date**: 2026-12-03
- **Licence / terms**: FSO terms of use; the FSO's published data tables carry the code OPEN-BY ("Open use. Must
  provide the source"), but the PxWeb tables themselves state no terms. Source to cite: Federal Statistical Office
  (FSO), Federal Population Census 2000. Raw files are not versioned (regenerate with
  `pipeline/download_bfs_switzerland_vz2000_timeline.py`).
- **Reference date**: census day 5 December 2000 (resident population at economic residence).
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
  - `religion.part00.json` (288995 bytes, SHA-256 057642b85b3b45b493643a145f84194374392484040de6ccb230e3a6800e467a)
  - `language.part00.json` (212615 bytes, SHA-256 31459ac3e481abac16ec6fc3fbd4c4e6f60327747da1c04f325217d510e0bad7)
  - `language.part01.json` (211188 bytes, SHA-256 615513946866337813b3e82513cfe53901d1e7d59635c5c916a0771e79537bd1)
  - `language.part02.json` (210084 bytes, SHA-256 16cd69b987b44789835fe82e0076c5b5acc9b14d5d6996b1647ffde93af23fb6)
  - `language.part03.json` (207294 bytes, SHA-256 dea0290ca407e8f498de46dbccf3321993f389d7a6f448f470d2cf96203a38b9)
  - `language.part04.json` (68574 bytes, SHA-256 3c9323b1aa4fab15b3b0360b13ad4142d25ca5e4fe0de852b03b7b5c3cc54d99)
  - `birthplace.part00.json` (344680 bytes, SHA-256 532e11566d3e3760d70b8b34395de204cc898213a5ab39ba5528fb2b4009653b)
  - `mutations.csv` (299277 bytes, SHA-256 16428fa896ffd4fee38bb5ad6ffce363893c4a12a4fbf6066249a67ce8d082fe)
