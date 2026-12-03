"""Download the Northern Ireland Census 2001 key statistics (NISRA) on ethnic group, country of birth and religion,
for the timeline (QUESTIONS.md Q84).

The 2001 counterparts of the 2011 modes of download_nisra_ni_census2011_timeline.py:
  KS05  Country of Birth (7 categories)
  KS06  Ethnic Group (12)
  KS07A Religion (7; "No religion or religion not stated" published as one category)
The 2001 census of Northern Ireland asked no main-language or passport question (only knowledge of Irish): no 2001
counterpart of those modes.

Each workbook has a sheet LGD2014 (the 11 Local Government Districts of 2015, codes N09000001-N09000011), published
by NISRA on 27 September 2017 ("2001 Census - Key Statistics for Local Government District (2014) and District
Electoral Area (2014)"), besides the 26 pre-2015 districts (sheet LGD) and Northern Ireland (sheet NI). Open
Government Licence v3.0; ~2.8 MB -> versioned like the 2011 workbooks.

Usage: python download_nisra_ni_census2001_timeline.py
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
PAGE = "https://www.nisra.gov.uk/publications/2001-census-key-statistics-tables-ethnicity-identity-language-and-religion"
LGD2014_PAGE = ("https://www.nisra.gov.uk/publications/"
                "2001-census-key-statistics-local-government-district-2014-and-district-electoral-area")
OUT_DIR = schema.RAW_DIR / "uk" / "nisra_census2001_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
TABLES = {
    "ks05": "KS05 Country of Birth",
    "ks06": "KS06 Ethnic Group",
    "ks07a": "KS07A Religion",
}

SOURCE_MD = """# NISRA — Census 2001 (Northern Ireland) key statistics: country of birth, ethnic group, religion

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), 2001 Census key statistics (first published
  19 December 2002; republished on the NISRA website 31 March 2023, "Relocation of 2001 Census results to the NISRA
  website").
- **Page**: {page}
- **Tables** (file URL):
{tables}
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (https://www.nisra.gov.uk/crown-copyright,
  https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Attribution: "Source: NISRA, Census 2001".
  Raw files versioned.
- **Reference date**: census day, 29 April 2001 (all persons = usually resident population).
- **Disclosure control** (Cover_sheet): "small counts in all tables issued for Northern Ireland are adjusted" and
  records were swapped; the cells of a row add up to its total, but districts need not add up exactly to Northern
  Ireland and the same area's total can differ by a few persons between tables.
- **Use**: older figures for the timeline (QUESTIONS.md Q84), counterpart of `uk/nisra_census2011_timeline`.
- **Layout**: sheets Cover_sheet, (NRA, DO,) Settlement, OA, SOA, Ward, DEA2014, LGD2014, LGD, AA1998, AA, NUTS3, ELB,
  HSSB, NI. Each data sheet: title rows, then a header row (geography name, code, "All persons", the counts
  "<variable>: <category>" and the same categories as percentages "... (%)", not used); sheet NI has no code column.
  Notes on the Cover_sheet: KS05 "European Union as defined on Census day (29 April 2001). 'Other EU countries'
  includes United Kingdom; part not specified and Ireland; part not specified"; KS07A "The term Catholic includes
  those respondents who gave their religion as Catholic or Roman Catholic".
- **LGD2014** ({lgd_page}, published 27 September 2017): the 2001 key statistics for the 11 Local Government
  Districts that replaced the 26 districts in 2015 (N09000001-N09000011); "Census data are aggregated within
  different boundaries essentially by assembling small geographical building bricks" (Cover_sheet, lineage). They are
  NISRA's official figures for the new districts; nothing is re-estimated here.
- **Files**:
{files}
- **Transform**: `pipeline/transform_nisra_ni_census2001_timeline.py` ->
  `data/processed/uk_nisra_census2001_timeline.csv`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tables, files = [], []
    for name, title in TABLES.items():
        url = f"{BASE}/census-2001-{name}.xlsx"
        r = requests.get(url, headers=HEADERS, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{url}: not an xlsx file")
        path = OUT_DIR / f"census-2001-{name}.xlsx"
        path.write_bytes(r.content)
        tables.append(f"  - {title}: {url}")
        files.append(f"  - `{path.name}` ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(path, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        page=PAGE, lgd_page=LGD2014_PAGE, tables="\n".join(tables), files="\n".join(files),
        date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
