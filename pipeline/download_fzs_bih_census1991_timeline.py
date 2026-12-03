"""Download the 1991 census bulletin on ethnicity, mother tongue and religion of Bosnia and Herzegovina, as
republished by the Institute for Statistics of the Federation of BiH (FZS), for the first position of the timeline
(year 2000; QUESTIONS.md Q125).

Page "Popis stanovništva 1991" (https://fzs.ba/index.php/popis-stanovnistva/popis-stanovnistva-1991-i-stariji/)
links the bulletins of the 1991 census as PDF files with a text layer. Used here:

  Etnicka-obiljezja-stanovnistva-bilten-233.pdf   "Etnička obilježja stanovništva - rezultati za Republiku i po
      opštinama, 1991" (Statistički bilten 233, Zavod za statistiku Republike Bosne i Hercegovine, Sarajevo, October
      1993): tables 1-3 = population of the Republic by declared ethnic affiliation, mother tongue and religion.

The PDF is converted with `pdftotext -raw -enc UTF-8` (Xpdf 4; Git for Windows ships it in /mingw64/bin), which keeps
every table row on one line, and the text is saved next to it.

No licence or reuse statement was found on fzs.ba, so the files are NOT versioned (see .gitignore); this script
regenerates them.

Usage: .venv\\Scripts\\python.exe pipeline/download_fzs_bih_census1991_timeline.py
Writes data/raw/bih/fzs_census1991_timeline/{bilten-233.pdf, bilten-233.txt, SOURCE.md}.
"""
from __future__ import annotations

import datetime as dt
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

PAGE = "https://fzs.ba/index.php/popis-stanovnistva/popis-stanovnistva-1991-i-stariji/"
URL = "https://fzs.ba/wp-content/uploads/2016/06/Etnicka-obiljezja-stanovnistva-bilten-233.pdf"
OUT_DIR = schema.RAW_DIR / "bih" / "fzs_census1991_timeline"

SOURCE_MD = """# FZS — 1991 census of Bosnia and Herzegovina, bulletin 233 "Etnička obilježja stanovništva" (timeline)

- **Publisher of the file**: Federalni zavod za statistiku (FZS, Institute for Statistics of the Federation of
  Bosnia and Herzegovina), page "Popis stanovništva 1991": {page}
- **Publication**: "Popis stanovništva, domaćinstava, stanova i poljoprivrednih gazdinstava 1991. Etnička obilježja
  stanovništva - rezultati za Republiku i po opštinama", Statistički bilten 233, Zavod za statistiku Republike Bosne
  i Hercegovine, Sarajevo, October 1993. Tables 1-3: population of the Republic by declared ethnic affiliation
  ("nacionalna pripadnost"), mother tongue ("maternji jezik") and religion ("vjerska pripadnost"), each with its
  total (4 377 033) and the structure in %.
- **URL**: {url}
- **Download date**: {date}
- **Licence**: no licence or reuse statement found on fzs.ba; treated as unclear (CLAUDE.md): figures shown citing
  the source, raw files not versioned (regenerate with `pipeline/download_fzs_bih_census1991_timeline.py`). The
  bulletin asks users to cite the source.
- **Reference date**: census of 31 March 1991, Republic of Bosnia and Herzegovina (whole country).
- **Notes of the bulletin**: final figures, slightly different from the first results; answers that could not be
  read by the optical reader are in "NEPOZNATO" (unknown). The tables by municipality (tables 4-6) use the 109
  municipalities of 1991, which are not today's entities or cantons: they are not used.
- **Text**: `bilten-233.txt` = `pdftotext -raw -enc UTF-8 bilten-233.pdf` ({tool}). Labels that contain Č, Ć or Đ
  are set in a second font whose text layer is shifted by 29 code points (e.g. "0$Ĉ$5," = "MAĐARI"); the transform
  undoes the shift with a fixed table and refuses any label that does not decode to capital letters.
- **Use**: 1991 figures for the first position of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_fzs_bih_census1991_timeline.py`.
- **Files** (size, SHA-256):
{files}
"""


def main() -> int:
    tool = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    if not Path(tool).exists() and not shutil.which(tool):
        print("pdftotext not found (Xpdf/Poppler command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    version = subprocess.run([tool, "-v"], capture_output=True, text=True)
    tool_version = (version.stdout or version.stderr).splitlines()[0].strip()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    content = tl.get(URL, timeout=600)
    if not content.startswith(b"%PDF"):
        raise ValueError(f"{URL}: not a PDF file")
    pdf, txt = OUT_DIR / "bilten-233.pdf", OUT_DIR / "bilten-233.txt"
    pdf.write_bytes(content)
    subprocess.run([tool, "-raw", "-enc", "UTF-8", str(pdf), str(txt)], check=True)
    text = txt.read_bytes()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, url=URL, date=dt.date.today().isoformat(), tool=tool_version,
                         files="\n".join([tl.file_line(pdf.name, content), tl.file_line(txt.name, text)])),
        encoding="utf-8")
    print(pdf.name, len(content), "bytes;", txt.name, len(text), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
