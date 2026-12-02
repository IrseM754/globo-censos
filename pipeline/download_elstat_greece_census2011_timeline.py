"""Download the Greek 2011 Population and Housing Census tables (ELSTAT) for the timeline (QUESTIONS.md Q84).

What ELSTAT publishes for 2011 and where (checked 2026-12-02): publication "Demographic characteristics / 2011"
(SAM03, https://www.statistics.gr/el/statistics/-/publication/SAM03/2011; the tables are listed on the Greek page
only, the English page has no tables and the download link with locale=en returns an empty file). Used tables (.xls,
Greek only, revision of 20-3-2014 of the census results):
  - Α01 resident population by sex, age group and place of birth (region of Greece, foreign country): the country
    and the 13 regions (Περιφέρειες);
  - Α04 resident population by citizenship, sex and marital status: the country and the 13 regions, every
    citizenship published (countries grouped by continent, with subtotals);
  - Β07 resident population by sex and citizenship group (Greece, EU countries, other European countries, Asian
    countries, other countries / stateless / not stated): the country, regions and the 74 regional units.
Not used: Α05 (same citizenships by age: same totals), Β01/Β02 (place of birth relative to the place of residence:
"in the regional unit / municipality of residence", "elsewhere", "abroad"), Β09 (citizenship groups by municipality:
the 2011 municipalities have no geometry in the project, the LAU2024 units of Greece are local communities). ELSTAT
did not ask ethnicity, language or religion in 2011.

Licence: ELSTAT "Copyright and reuse of data" (https://www.statistics.gr/en/pneumatika-diakaiomata-kai-epanachresimopoiese-stoicheion,
Copyright_Reuse_Policy_EN.pdf): free reuse, commercial or not, without payment or written licence, provided the
source is indicated and any modification (including translation) is stated as such, with ELSTAT bearing no
responsibility for it. Raw files are versioned.

The download links are Liferay portlet URLs (documentID + portlet instance); they are read from the publication page
by table number and checked against the file name ELSTAT sends (Content-Disposition). SHA-256 in SOURCE.md.

Saves to data/raw/ellada/elstat_census2011_timeline/.

Usage: .venv\\Scripts\\python.exe pipeline/download_elstat_greece_census2011_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.statistics.gr/el/statistics/-/publication/SAM03/2011"
REUSE = "https://www.statistics.gr/en/pneumatika-diakaiomata-kai-epanachresimopoiese-stoicheion"
OUT_DIR = schema.RAW_DIR / "ellada" / "elstat_census2011_timeline"
HEADERS = {"User-Agent": "census-globe-pipeline"}
# table number on the page (Greek capital letters) -> file name ELSTAT sends
TABLES = {
    "Α01": "A1602_SAM03_TB_DC_00_2011_A01_F_GR.xls",
    "Α04": "A1602_SAM03_TB_DC_00_2011_A04_F_GR.xls",
    "Β07": "A1602_SAM03_TB_DC_00_2011_B07_F_GR.xls",
}

SOURCE_MD = """# ELSTAT — 2011 Population and Housing Census, demographic characteristics (timeline)

- **Publisher**: Hellenic Statistical Authority (ELSTAT), www.statistics.gr.
- **Reference date**: census of 10–24 May 2011, resident (usual) population; reference year 2011. Results as revised
  on 20 March 2014.
- **Download date**: {date}
- **Licence**: ELSTAT "Copyright and reuse of data" ({reuse}, Copyright_Reuse_Policy_EN.pdf): the statistical data
  published on ELSTAT's website can be reused, for commercial and non-commercial purposes, without payment or
  written licence, provided the source is indicated and any modification of the data or text, including
  translation, is stated clearly to the end user, together with the fact that ELSTAT bears no responsibility for the
  result of the modification. The map shows the tables re-arranged (sex and age / marital status totals only,
  regional units summed into NUTS 3 regions) and the category names translated into English by this project.
  Raw files are versioned.
- **Source page**: {page} (publication "Δημογραφικά χαρακτηριστικά / 2011", section "Πίνακας"; the tables exist in
  Greek only). The download links are portlet URLs with a `documentID`; each one is listed below.
- **Tables**:
  - Α01. Μόνιμος πληθυσμός κατά φύλο, ομάδες ηλικιών και τόπο γέννησης (Περιφέρεια, χώρα εξωτερικού). Σύνολο
    Χώρας, Περιφέρειες (resident population by sex, age group and place of birth: region of Greece or abroad).
  - Α04. Μόνιμος Πληθυσμός κατά υπηκοότητα, φύλο και οικογενειακή κατάσταση. Σύνολο χώρας, Περιφέρειες (resident
    population by citizenship, sex and marital status).
  - Β07. Μόνιμος Πληθυσμός κατά φύλο και ομάδες υπηκοοτήτων. Περιφερειακές Ενότητες (resident population by sex and
    citizenship group, by regional unit).
- **Files**:
{files}
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_elstat_greece_census2011_timeline.py`.
"""


def links(page: str) -> dict[str, str]:
    """{table number: download URL} from the publication page (title text after the link)."""
    out = {}
    for m in re.finditer(r'<a[^>]+href="([^"]*documentID=\d+[^"]*)"[^>]*>(.*?)</a>', page, re.S):
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(2))).split())
        for number in TABLES:
            if title.startswith(number + "."):
                out[number] = html.unescape(m.group(1))
    return out


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.get(PAGE, headers=HEADERS, timeout=120)
    r.raise_for_status()
    found = links(r.text)
    missing = set(TABLES) - set(found)
    if missing:
        raise ValueError(f"tables not found on {PAGE}: {sorted(missing)}")
    lines = []
    for number, name in TABLES.items():
        url = found[number]
        r = requests.get(url, headers=HEADERS, timeout=300)
        r.raise_for_status()
        sent = re.search(r'filename="([^"]+)"', r.headers.get("Content-Disposition", ""))
        if not sent or sent.group(1) != name:
            raise ValueError(f"{number}: ELSTAT sent {sent and sent.group(1)!r}, expected {name}")
        if not r.content.startswith(b"\xd0\xcf\x11\xe0"):   # OLE2 (.xls)
            raise ValueError(f"{number}: not an .xls file")
        (OUT_DIR / name).write_bytes(r.content)
        doc = re.search(r"documentID=(\d+)", url).group(1)
        lines.append(f"  - `{name}` — table {number}, documentID {doc}: {url} ({len(r.content)} bytes, "
                     f"SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(name, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(date=dt.date.today().isoformat(), reuse=REUSE, page=PAGE, files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
