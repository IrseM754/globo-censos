# FZS — 1991 census of Bosnia and Herzegovina, bulletin 233 "Etnička obilježja stanovništva" (timeline)

- **Publisher of the file**: Federalni zavod za statistiku (FZS, Institute for Statistics of the Federation of
  Bosnia and Herzegovina), page "Popis stanovništva 1991": https://fzs.ba/index.php/popis-stanovnistva/popis-stanovnistva-1991-i-stariji/
- **Publication**: "Popis stanovništva, domaćinstava, stanova i poljoprivrednih gazdinstava 1991. Etnička obilježja
  stanovništva - rezultati za Republiku i po opštinama", Statistički bilten 233, Zavod za statistiku Republike Bosne
  i Hercegovine, Sarajevo, October 1993. Tables 1-3: population of the Republic by declared ethnic affiliation
  ("nacionalna pripadnost"), mother tongue ("maternji jezik") and religion ("vjerska pripadnost"), each with its
  total (4 377 033) and the structure in %.
- **URL**: https://fzs.ba/wp-content/uploads/2016/06/Etnicka-obiljezja-stanovnistva-bilten-233.pdf
- **Download date**: 2026-12-03
- **Licence**: no licence or reuse statement found on fzs.ba; treated as unclear (CLAUDE.md): figures shown citing
  the source, raw files not versioned (regenerate with `pipeline/download_fzs_bih_census1991_timeline.py`). The
  bulletin asks users to cite the source.
- **Reference date**: census of 31 March 1991, Republic of Bosnia and Herzegovina (whole country).
- **Notes of the bulletin**: final figures, slightly different from the first results; answers that could not be
  read by the optical reader are in "NEPOZNATO" (unknown). The tables by municipality (tables 4-6) use the 109
  municipalities of 1991, which are not today's entities or cantons: they are not used.
- **Text**: `bilten-233.txt` = `pdftotext -raw -enc UTF-8 bilten-233.pdf` (pdftotext version 4.00). Labels that contain Č, Ć or Đ
  are set in a second font whose text layer is shifted by 29 code points (e.g. "0$Ĉ$5," = "MAĐARI"); the transform
  undoes the shift with a fixed table and refuses any label that does not decode to capital letters.
- **Use**: 1991 figures for the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_fzs_bih_census1991_timeline.py`.
- **Files** (size, SHA-256):
  - `bilten-233.pdf` (660673 bytes) — 2d69f138e6453fde6a0c8f8cfe7f33b9b7da060d545890ad51e7834174362a20
  - `bilten-233.txt` (74539 bytes) — 12405e9f46a08802c317f11ff249beaf3d80010fbd7a90decc12611e74da8e35
