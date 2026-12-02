"""Download the Serbian 2002 census books on ethnicity, religion and mother tongue (SORS / RZS), for the timeline
(QUESTIONS.md Q84).

The SORS dissemination database (data.stat.gov.rs) has no 2002 table on these variables (area "Popis 2002" holds
only sex/age, literacy, education, marital status and citizens working abroad), so the source is the census books
(PDF with a text layer), publikacije.stat.gov.rs/G2002/Pdf/:
  G20024001.pdf  book 1 "Национална или етничка припадност - подаци по насељима" (February 2003): ethnicity of the
                 Republic, Central Serbia, Vojvodina, the City of Belgrade and every district (округ), municipality
                 and settlement; groups of more than 2,000 people shown, the rest in "Остали".
  G20024003.pdf  book 3 "Вероисповест, матерњи језик и национална или етничка припадност према старости и полу -
                 подаци по општинама" (May 2003): table 1 religion and table 2 mother tongue of the Republic, the
                 City of Belgrade, every district and municipality.
Both cover Serbia without AP Kosovo and Metohija (census not conducted there) and the territorial status of
1 January 2002. Also saved: the NSTJ territory tree of the 2011 census table 3102010403 page of data.stat.gov.rs
(areas and their municipalities, `nstj_territories_2011.json`), used by the transform to check that every 2002
district is made of the same municipalities as the NUTS 3 area of the same name.

SORS terms of use allow reuse with the source cited, so the files are versioned.

Usage: .venv\\Scripts\\python.exe pipeline/download_rzs_serbia_census2002_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://publikacije.stat.gov.rs/G2002/Pdf/"
BOOKS = {"G20024001.pdf": "book 1, ethnicity by settlement, municipality and district",
         "G20024003.pdf": "book 3, religion and mother tongue (tables 1 and 2) by municipality and district"}
TREE_PAGE = "https://data.stat.gov.rs/Home/Result/3102010403?languageCode=sr-Cyrl"
TREE_FILE = "nstj_territories_2011.json"
UA = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}
OUT_DIR = schema.RAW_DIR / "srbija" / "rzs_census2002_timeline"

SOURCE_MD = """# SORS — 2002 Census of Population, Households and Dwellings: ethnicity, religion and mother tongue by district (timeline)

- **Publisher**: Statistical Office of the Republic of Serbia (SORS / RZS; in 2002 Републички завод за статистику
  Србије), census books "Попис становништва, домаћинстава и станова у 2002.", publications site
  https://publikacije.stat.gov.rs/ .
- **Files** (as downloaded, unchanged):
{files}
- **Download date**: {date}
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): data "may be downloaded, reproduced,
  distributed, shared, and used for commercial and non-commercial purposes (unless otherwise indicated), provided
  that any changes to the data are clearly indicated" and SORS is cited. Changes made by this project: reshaping to
  the common long format, regions (NUTS 2) summed from their areas, and computing shares (value / published total).
- **Reference date**: 31 March 2002, 24:00 (census moment; permanent population). Territorial status of
  1 January 2002. The census was not conducted in AP Kosovo and Metohija (SORS note in the books).
- **Content**: book 1 lists ethnic groups with more than 2,000 members (the rest in "Остали", other); book 3 table 1
  = religion, table 2 = mother tongue (main languages, the rest in "Остали језици"); "–" = no occurrence. The NSTJ
  tree is the territory list (code, parent, name) embedded in the page of the 2011 census table 3102010403.
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_rzs_serbia_census2002_timeline.py` (text extracted with `pdftotext -table -enc UTF-8`,
  Xpdf 4).
"""


def tree() -> bytes:
    page = requests.get(TREE_PAGE, timeout=120, headers=UA)
    page.raise_for_status()
    for agg, data in re.findall(r"\$\('#(agg-\d+)'\)\.jstree\(\{\s*'core':\s*\{\s*'data'\s*:\s*(\[.*?\])\s*,",
                                page.text, re.S):
        nodes = json.loads(data)
        if any(n.get("id") == "RS110" for n in nodes):
            keep = [{"id": n["id"], "parent": n["parent"], "text": n["text"]} for n in nodes]
            return json.dumps({"page": TREE_PAGE, "dimension": agg, "nodes": keep}, ensure_ascii=False,
                              indent=0).encode("utf-8")
    raise RuntimeError("no NSTJ territory tree on the page")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, what in BOOKS.items():
        r = requests.get(BASE + name, timeout=300, headers=UA)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            raise RuntimeError(f"{name}: not a PDF")
        (OUT_DIR / name).write_bytes(r.content)
        lines.append(f"  - `{name}` — {BASE}{name} ({what}; {len(r.content)} bytes, "
                     f"SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(name, len(r.content), "bytes")
    body = tree()
    (OUT_DIR / TREE_FILE).write_bytes(body)
    lines.append(f"  - `{TREE_FILE}` — territory tree of {TREE_PAGE} ({len(body)} bytes, "
                 f"SHA-256 {hashlib.sha256(body).hexdigest()})")
    print(TREE_FILE, len(body), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(files="\n".join(lines), date=dt.date.today().isoformat()),
                                       encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
