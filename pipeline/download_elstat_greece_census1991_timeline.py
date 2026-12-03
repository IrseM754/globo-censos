r"""Download the Greek 1991 Population Census tables by citizenship (ELSTAT) for the first step of the timeline
(QUESTIONS.md Q125: the last census up to the year 2000).

What ELSTAT publishes for 1991 and where (checked 2026-12-03): publication "Demographic characteristics / 1991"
(SAM03, https://www.statistics.gr/el/statistics/-/publication/SAM03/1991; Greek page). Census of 17 March 1991,
de facto (πραγματικός) population. Tables used (.xls, Greek only):
  - 15  population by citizenship and sex: the whole country (and its urban / semi-urban / rural areas, not used),
        every citizenship, with Greek, "Greek and USA" and "Greek and other" listed separately.
  - 17  population of Greek and foreign citizenship by sex: the country, the geographic departments and the nomoi
        (prefectures; the Greater Athens area "Περιφέρεια Πρωτευούσης" apart from the rest of Attica, Mount Athos
        separate). Categories: "Ελληνική (1)", "Ξένη", "Χωρίς υπηκοότητα".
Not used: 16 (Greek / EU / other foreign by age, whole country: same totals as 17). The 1991 census has no
published table of country of birth, ethnicity, language or religion (publications SAM01-SAM07 of 1991 checked).

Licence: ELSTAT "Copyright and reuse of data"
(https://www.statistics.gr/en/pneumatika-diakaiomata-kai-epanachresimopoiese-stoicheion): free reuse, commercial or
not, provided the source is indicated and any modification (including translation) is stated. Raw files versioned.

The download links are Liferay portlet URLs (documentID + portlet instance); they are read from the publication page
by table number and checked against the file name ELSTAT sends (Content-Disposition). SHA-256 in SOURCE.md.

Usage:  .venv\Scripts\python.exe pipeline/download_elstat_greece_census1991_timeline.py
Writes data/raw/ellada/elstat_census1991_timeline/{A1602_SAM03_TB_DC_00_1991_15_F_GR.xls, ..._17_F_GR.xls, SOURCE.md}.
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

PAGE = "https://www.statistics.gr/el/statistics/-/publication/SAM03/1991"
REUSE = "https://www.statistics.gr/en/pneumatika-diakaiomata-kai-epanachresimopoiese-stoicheion"
OUT_DIR = schema.RAW_DIR / "ellada" / "elstat_census1991_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}
# table number on the page -> file name ELSTAT sends
TABLES = {
    "15": "A1602_SAM03_TB_DC_00_1991_15_F_GR.xls",
    "17": "A1602_SAM03_TB_DC_00_1991_17_F_GR.xls",
}

SOURCE_MD = """# ELSTAT — 1991 Population Census, population by citizenship (timeline)

- **Publisher**: Hellenic Statistical Authority (ELSTAT), www.statistics.gr.
- **Reference date**: census of 17 March 1991, de facto (πραγματικός) population, 10 259 900 persons; reference
  year 1991 (the last census up to 2000: what Greece shows at the first step of the timeline).
- **Download date**: {date}
- **Licence**: ELSTAT "Copyright and reuse of data" ({reuse}): the statistical data published on ELSTAT's website
  can be reused, for commercial and non-commercial purposes, without payment or written licence, provided the
  source is indicated and any modification of the data or text, including translation, is stated clearly to the end
  user, together with the fact that ELSTAT bears no responsibility for the result of the modification. The map shows
  the tables re-arranged (both sexes only, nomoi summed into NUTS 2 / NUTS 3 regions) and the category names
  translated into English by this project. Raw files are versioned.
- **Source page**: {page} (publication "Δημογραφικά χαρακτηριστικά / 1991", section "Πίνακας"; the tables exist in
  Greek only). The download links are portlet URLs with a `documentID`; each one is listed below.
- **Tables**:
  - 15. Πληθυσμός κατά υπηκοότητα και φύλο. Σύνολο Ελλάδος, αστικές, ημιαστικές και αγροτικές περιοχές (population
    by citizenship and sex; only the block of the whole country is used).
  - 17. Πληθυσμός ελληνικής και ξένης υπηκοότητας κατά φύλο. Σύνολο Ελλάδος, γεωγραφικά διαμερίσματα και νομοί
    (population of Greek and foreign citizenship by sex: country, geographic departments, nomoi).
- **Files**:
{files}
- **Also read** (not downloaded here): table Μ02 of the 2001 census
  (`../elstat_census2001_timeline/A1602_SAM03_TB_DC_00_2001_M02_F_GR.xls`), only for the composition of the 13
  regions in nomoi.
- **Use**: first step of the timeline (QUESTIONS.md Q125). Transform:
  `pipeline/transform_elstat_greece_census1991_timeline.py`.
"""


def links(page: str) -> dict[str, str]:
    """{table number: download URL} from the publication page (title text of the link)."""
    out = {}
    for m in re.finditer(r'<a([^>]+)>(.*?)</a>', page, re.S):
        href = re.search(r'href="([^"]*documentID=\d+[^"]*)"', m.group(1))
        if not href:
            continue
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(2))).split())
        for number in TABLES:
            if title.startswith(number + "."):
                out[number] = html.unescape(href.group(1))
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
