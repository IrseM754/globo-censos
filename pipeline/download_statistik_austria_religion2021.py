"""Download Statistik Austria's table of the population by religion and Bundesland in 2021 (voluntary additional
questions of the Microcensus labour force survey), the newest official figure on religion in Austria.

Usage:  .venv\\Scripts\\python.exe pipeline/download_statistik_austria_religion2021.py
Writes data/raw/osterreich/statistik_austria_religion2021/{page.html, Religion_2021_Bundesland.ods, SOURCE.md}.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

PAGE = ("https://www.statistik.at/statistiken/bevoelkerung-und-soziales/bevoelkerung/"
        "weiterfuehrende-bevoelkerungsstatistiken/religionsbekenntnis")
FILES = {"page.html": PAGE,
         "Religion_2021_Bundesland.ods": "https://www.statistik.at/fileadmin/pages/439/neu__Religion_2021_Bundesland.ods"}
OUT_DIR = schema.RAW_DIR / "osterreich" / "statistik_austria_religion2021"

SOURCE_MD = """# Statistik Austria — Population by religion and Bundesland, 2021 (Microcensus additional questions)

- **Publisher**: STATISTIK AUSTRIA (Bundesanstalt Statistik Österreich).
- **Page**: https://www.statistik.at/statistiken/bevoelkerung-und-soziales/bevoelkerung/weiterfuehrende-bevoelkerungsstatistiken/religionsbekenntnis
  (saved as `page.html`), table "Bevölkerung 2021 nach ausgewählter Religion bzw. Kirche und Religionsgesellschaft
  und Bundesland – absolut in 1 000 und in Prozent" (created 5 May 2022).
- **What it is**: a **sample survey**, not a census: voluntary additional questions on religious affiliation in the
  Microcensus labour force survey, 1st to 4th quarter 2021, weighted to the population. Figures in thousands
  (unrounded estimates). The table's own note: values under 6 000 persons are subject to very large sampling
  error and values under 3 000 persons cannot be interpreted statistically; "Andere Religion, Konfession oder
  Glaubensgemeinschaft" includes Judaism, Hinduism, Buddhism, the state-registered confessional communities and
  other religions. Religion has not been asked in an Austrian census since 2001.
- **Reference period**: annual average 2021.
- **Download date**: {date}
- **Licence**: Statistik Austria, CC BY 4.0 (as `../statistik_austria_bevstand/SOURCE.md`). Source to cite:
  STATISTIK AUSTRIA, Zusatzfragen zur Mikrozensus-Arbeitskräfteerhebung zu "Religionszugehörigkeit" 2021.
  Raw files versioned.
- **Use**: current figure of the Religion mode for Austria and its nine Bundesländer (NUTS 2). Transform:
  `pipeline/transform_statistik_austria_religion2021.py`.
- **Files** (URL, size, SHA-256):
{files}
"""


def main() -> int:
    tl.download(OUT_DIR, FILES, SOURCE_MD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
