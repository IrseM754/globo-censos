"""Download Northern Ireland Census 2011 key statistics tables (NISRA) for the timeline (QUESTIONS.md Q84).

The 2011 counterparts of the modes of transform_nisra_ni.py (Census 2021 main statistics):
  KS201NI Ethnic group
  KS204NI Country of birth
  KS206NI Passports held (classification 2: one answer per person, combinations of UK / Ireland / other, like
          the 2021 MS-A20; classification 1, KS205NI, counts each passport and adds up to more than the population)
  KS207NI Main language
  KS211NI Religion
Each workbook has one sheet per geography; the transform uses LGD2014 (the 11 Local Government Districts in use
since 2015, N09 codes, published by NISRA for 2011 on 30 January 2014) and NI.

Saves, as-is, to data/raw/uk/nisra_census2011_timeline/ with a SOURCE.md (SHA-256). Open Government Licence v3.0
(NISRA crown copyright page); ~5 MB -> versioned.

Usage: python download_nisra_ni_census2011_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.nisra.gov.uk/system/files/statistics"
PAGE = "https://www.nisra.gov.uk/publications/2011-census-key-statistics-tables-ethnicity-identity-language-and-religion"
LGD2014_PAGE = "https://www.nisra.gov.uk/publications/2011-census-key-statistics-new-11-districts-northern-ireland"
GUIDANCE = ("https://www.nisra.gov.uk/files/nisra/publications/"
            "2011-census-results-new-11-districts-guidance-note.pdf")
OUT_DIR = schema.RAW_DIR / "uk" / "nisra_census2011_timeline"
HEADERS = {"User-Agent": "census-globe-pipeline"}
TABLES = {
    "ks201ni": "KS201NI Ethnic Group",
    "ks204ni": "KS204NI Country of Birth",
    "ks206ni": "KS206NI Passports Held (Classification 2)",
    "ks207ni": "KS207NI Main Language",
    "ks211ni": "KS211NI Religion",
}

SOURCE_MD = """# NISRA — Census 2011 (Northern Ireland) key statistics: ethnic group, country of birth, passports held, main language, religion

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), 2011 Census key statistics
  (first published 11 December 2012; republished on the NISRA website 1 August 2022).
- **Page**: {page}
- **Tables** (file URL):
{tables}
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (https://www.nisra.gov.uk/crown-copyright,
  https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Attribution: "Source: NISRA, Census 2011".
  Raw files versioned.
- **Reference date**: census day, 27 March 2011 (usual residents; main language: usual residents aged 3 and over).
- **Use**: older figures for the timeline (QUESTIONS.md Q84), counterpart of `uk/nisra_census2021`.
- **Layout**: sheets Cover_sheet, Settlement 2015, SA, SOA, Ward, LGD, DEA2014, LGD2014, AA, NUTS3, ELB, HSCT, NI.
  Each data sheet: title rows, then a header row whose first cell is the geography name ("LGD2014", "Geography"),
  with the code, the total ("All usual residents"...), the counts ("<variable>: <category>") and the same
  categories as percentages ("... (%)", not used). Notes are on the Cover_sheet (KS206NI: "Other" includes British
  Overseas Territories; KS204NI/KS206NI: EU and EEA as defined on census day).
- **LGD2014** ({lgd_page}): the 11 Local Government Districts that replaced the 26 districts in 2015 (codes
  N09000001-N09000011). NISRA's guidance note ({guidance}) explains that these 2011 figures are not exact counts from
  the census database but were produced by aggregating the published Small Area statistics with a look-up that
  allocates each Small Area to one of the new districts (to avoid disclosure by differencing). They are NISRA's
  official figures for the new districts; nothing is re-estimated here.
- **Files**:
{files}
- **Transform**: `pipeline/transform_nisra_ni_census2011_timeline.py` ->
  `data/processed/uk_nisra_census2011_timeline.csv`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tables, files = [], []
    for name, title in TABLES.items():
        url = f"{BASE}/census-2011-{name}.xlsx"
        r = requests.get(url, headers=HEADERS, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{url}: not an xlsx file")
        path = OUT_DIR / f"census-2011-{name}.xlsx"
        path.write_bytes(r.content)
        tables.append(f"  - {title}: {url}")
        files.append(f"  - `{path.name}` ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(path, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        page=PAGE, lgd_page=LGD2014_PAGE, guidance=GUIDANCE, tables="\n".join(tables), files="\n".join(files),
        date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
