"""Download the 2002 First National General Population Census of Georgia (State Department of Statistics, today
Geostat) for the timeline (QUESTIONS.md Q84).

What is published for 2002 and where (checked 2026-12-03):
- Geostat archive folder "2002 General Population Census Results"
  (https://www.geostat.ge/ka/modules/categories/877; the English folder is empty): the five printed volumes as PDF,
  Georgian only, no spreadsheet and nothing in PxWeb. Volume I (2003) holds the ethno-cultural tables:
    table #22  permanent population by ethnicity (10 groups shown "of which") for the regions (mkhare), the cities
               of republican subordination and the districts (raioni)
    table #23  population by native language "of own ethnicity" / other languages, by region (not a distribution
               of mother tongues: not used)
    table #27  population by citizenship and place of birth, Georgia only (not used)
    table #29  population by religion for the regions
  Volume II (villages: total and predominant ethnicity only) is used for nothing but its introduction, which lists
  the parts of Abkhazia and of the former South Ossetian autonomous oblast that were (not) enumerated.
- The PDF text layer is in the legacy AcadNusx font encoding (Georgian letters drawn from Latin codes, e.g.
  "qarTveli" = ქართველი); the transform decodes it. Each PDF is converted to text with
  `pdftotext -table -enc UTF-8` (Xpdf 4; Git for Windows ships it in /mingw64/bin), which keeps the columns aligned.
- Geostat, "2014 General Population Census: main results" release (2016, English): only its note that Tbilisi grew
  between the censuses "at the expense of former rural areas of Mtskheta and Gardabani municipalities" is used (the
  transform shows those units as "no data").

Licence: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for any
purpose citing Geostat as the source, so the files (~4.9 MB) can be versioned. SHA-256 recorded in SOURCE.md.

Saves to data/raw/georgia/geostat_census2002_timeline/.

Usage: .venv\\Scripts\\python.exe pipeline/download_geostat_georgia_census2002_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT_DIR = schema.RAW_DIR / "georgia" / "geostat_census2002_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
TERMS = "https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi"
FOLDER = "https://www.geostat.ge/ka/modules/categories/877"
# saved name -> URL (all PDFs)
FILES = {
    "vol1": "https://www.geostat.ge/media/44559/I-tomi.pdf",
    "vol2": "https://www.geostat.ge/media/44560/II-tomi-.pdf",
    "census2014_release_en": "https://geostat.ge/media/22759/Census_release_ENG_2016.pdf",
}

SOURCE_MD = """# Geostat — 2002 First National General Population Census of Georgia: ethnicity and religion (timeline)

- **Publisher**: State Department of Statistics of Georgia (today the National Statistics Office of Georgia, Geostat),
  "საქართველოს მოსახლეობის 2002 წლის პირველი ეროვნული საყოველთაო აღწერის შედეგები", volumes I (2003) and II (2003).
  Archive folder: {folder} ("2002 General Population Census Results"; Georgian only, PDF only).
- **Reference date**: census of 17-24 January 2002 (permanent population; reference date 17 January 2002).
  Coverage: the territory under Georgian jurisdiction. In Abkhazia only the Kodori gorge (23 villages) was enumerated,
  in the former South Ossetian autonomous oblast only 19 villages of the Didi and Patara Liakhvi valleys and 83
  villages of Akhalgori district (volume II, introduction).
- **Download date**: {date}
- **Licence**: Geostat terms of use ({terms}): Geostat allows downloading, using, adapting, modifying, creating
  derivative works of and sharing its statistical data for any purpose without prior permission; users should
  indicate Geostat as the source. Files versioned.
- **Files** (each PDF also converted to `<name>.txt` with `pdftotext -table -enc UTF-8`, {tool}):
{files}
- **Tables used** (volume I; text layer in the AcadNusx font encoding, decoded by the transform):
  - table #22 (p. 113-116): permanent population by ethnicity — total and 10 groups ("of which") by region, city of
    republican subordination and district -> `culture/ethnicity` (residual = total − listed groups, shown as
    "Other ethnicities (not listed separately)")
  - table #29 (p. 133): population by religion by region -> `religion/religion`
  - Not used: table #23 (native language "of own ethnicity" vs other languages: not a distribution by mother tongue),
    table #27 (citizenship: Georgia only).
- **Other file**: `census2014_release_en.pdf` (Geostat, 2014 census main results, 2016): note that Tbilisi grew after
  2002 at the expense of rural areas of Mtskheta and Gardabani (Parliament resolution of 27 December 2006,
  https://www.matsne.gov.ge/ka/document/view/44278). Batumi took territory from Khelvachauri and Kobuleti in 2011
  (Parliament resolution 4757-Is of 14 June 2011, https://matsne.gov.ge/ka/document/view/45670). Used only to decide
  which 2002 units are not identical to today's units ("no data").
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_geostat_georgia_census2002_timeline.py`.
"""


def call(url: str) -> requests.Response:
    for attempt in range(4):
        try:
            r = requests.get(url, headers=HEADERS, timeout=300)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if attempt == 3:
                raise
            print(f"  retry after {e}")
            time.sleep(10 * (attempt + 1))
    raise AssertionError


def main() -> int:
    tool = shutil.which("pdftotext")
    if not tool:
        print("pdftotext not found (Xpdf command-line tools; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    version = subprocess.run([tool, "-v"], capture_output=True, text=True)
    tool_version = (version.stdout or version.stderr).splitlines()[0].strip()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for name, url in FILES.items():
        content = call(url).content
        if not content.startswith(b"%PDF"):
            raise ValueError(f"{url} did not return a PDF")
        pdf = OUT_DIR / f"{name}.pdf"
        pdf.write_bytes(content)
        lines.append(f"  - `{pdf.name}` — {url} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        print(pdf.name, len(content), "bytes")
        subprocess.run([tool, "-table", "-enc", "UTF-8", str(pdf), str(pdf.with_suffix(".txt"))], check=True)
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(folder=FOLDER, date=dt.date.today().isoformat(), terms=TERMS, tool=tool_version,
                         files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
