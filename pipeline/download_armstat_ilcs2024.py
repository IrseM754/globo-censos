"""Download Armstat's "Migration Snapshot of the Republic of Armenia, 2024" and extract its text
(QUESTIONS.md Q70 = 1: a national variant of the country-of-birth mode from the ILCS 2024 survey).

Table 5 of the report, "Distribution of the Permanent Resident Population by Country of Birth (2024)", comes from
the Integrated Living Conditions Survey (ILCS) 2024 (weighted estimates, 5 184 private households) and is published
only inside the PDF (English edition; no Armenian edition or spreadsheet is linked). The PDF is converted to text
with `pdftotext -layout` (Xpdf/Poppler command-line tool; Git for Windows ships it as /mingw64/bin/pdftotext), so
the transform reads plain text and the pipeline needs no PDF library in the .venv.

Usage:  .venv\\Scripts\\python.exe pipeline/download_armstat_ilcs2024.py
Writes data/raw/armenia/armstat_ilcs2024/migration_profile__2024_en.pdf (+ .txt) + SOURCE.md. The PDF and the text
are not versioned (Armstat: no open licence, .gitignore); SOURCE.md records their SHA-256.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "armenia" / "armstat_ilcs2024"
URL = "https://armstat.am/file/article/migration_profile__2024_en.pdf"
PDF = OUT / "migration_profile__2024_en.pdf"
TXT = PDF.with_suffix(".txt")

SOURCE_MD = """# Armstat — Migration Snapshot of the Republic of Armenia, 2024 (ILCS 2024), table 5

- **Publisher**: Statistical Committee of the Republic of Armenia (Armstat).
- **Publication**: "Migration Snapshot of the Republic of Armenia, 2024" (English edition), {url}
- **Table used**: Table 5 "Distribution of the Permanent Resident Population by Country of Birth (2024)", column
  "Absolute Numbers": Republic of Armenia (of which: Yerevan; RA Regions (Marzes)), Karabakh, Russian Federation,
  Ukraine, Other CIS Countries, Georgia, Other European Countries, Syrian Arab Republic, Other Countries; total
  3 095 429 ("Total Population Framework").
- **Survey**: Integrated Living Conditions Survey (ILCS) 2024, private households (5 184 selected), weighted with
  Armstat's population weights ("based on weighted population estimates"); question 1.06 (place of birth) of the
  household roster. **Republic of Armenia as a whole only**.
- **Reference year**: 2024.
- **Download date**: {today}
- **Licence**: no open licence. The website states "By using the website, please refer to Statistical Committee RA"
  and "All rights reserved". The figures are shown citing Armstat; **the PDF and its text are not versioned**
  (CLAUDE.md: sources without a clear licence), regenerate them with this script. Asking Armstat for permission is
  left to Phase 7.
- **Files** (not versioned):
  - `{pdf}` — {url} ({pdf_size} bytes, SHA-256 {pdf_sha})
  - `{txt}` — text of the PDF by `pdftotext -layout` ({tool}) ({txt_size} bytes, SHA-256 {txt_sha})
- **Reproduce**: `pipeline/download_armstat_ilcs2024.py` + `pipeline/transform_armstat_ilcs2024.py`
  -> `data/processed/armenia_armstat_ilcs2024.csv` (geometry: `data/boundaries/AMADM2024.*`, Armenia as one unit).
"""


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    tool = shutil.which("pdftotext")
    if not tool:
        print("pdftotext not found (Xpdf/Poppler command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF"):
        raise ValueError(f"{URL} did not return a PDF")
    PDF.write_bytes(r.content)
    subprocess.run([tool, "-layout", "-enc", "UTF-8", str(PDF), str(TXT)], check=True)
    version = subprocess.run([tool, "-v"], capture_output=True, text=True)
    tool_version = (version.stdout or version.stderr).splitlines()[0].strip()
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        url=URL, today=date.today().isoformat(), pdf=PDF.name, txt=TXT.name, tool=tool_version,
        pdf_size=PDF.stat().st_size, pdf_sha=sha(PDF), txt_size=TXT.stat().st_size, txt_sha=sha(TXT)), encoding="utf-8")
    print(f"{PDF.name}: {PDF.stat().st_size} bytes; {TXT.name}: {TXT.stat().st_size} bytes ({tool_version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
