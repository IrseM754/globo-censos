"""Download the Greek 2001 Population and Housing Census tables (ELSTAT) for the timeline (QUESTIONS.md Q84).

What ELSTAT publishes for 2001 and where (checked 2026-12-03): publication "Demographic characteristics / 2001"
(SAM03, https://www.statistics.gr/el/statistics/-/publication/SAM03/2001; Greek page only: the English page lists no
tables). Census of 18 March 2001, resident (μόνιμος) population. Used tables (.xls, Greek only):
  - Μ17 resident population of Greek and foreign citizenship by sex: the country, the geographic departments
    (γεωγραφικά διαμερίσματα, not NUTS regions) and the nomoi (prefectures; Attica split into its four nomarchies,
    Mount Athos separate). Categories: "Ελληνική (1)", "Ξένη", "Χωρίς υπηκοότητα - Αδιευκρίνιστη υπηκοότητα".
  - Μ28 resident population, foreigners by citizenship and age group: the country and the same nomoi, every foreign
    citizenship (= the "Ξένη" row of Μ17).
  - Μ02 resident population by sex and age group: the country, NUTS I zones, NUTS II regions (περιφέρειες), nomoi,
    municipalities and municipal districts. Used only for the composition of the 13 regions (which nomoi belong to
    each region) and as a check of the totals.
Not used: Μ15/Μ16 (citizenship for the whole country only), Μ26 (foreigners by education level: same totals as Μ28),
Μ29/Μ30 (foreigners by citizenship by municipality: foreigners only, and the 2001 Kapodistrias municipalities have no
geometry in the project). ELSTAT did not ask country of birth, ethnicity, language or religion in 2001 (no such table
in any 2001 census publication, SAM01–SAM07).

Licence: ELSTAT "Copyright and reuse of data" (https://www.statistics.gr/en/pneumatika-diakaiomata-kai-epanachresimopoiese-stoicheion,
Copyright_Reuse_Policy_EN.pdf): free reuse, commercial or not, without payment or written licence, provided the
source is indicated and any modification (including translation) is stated as such. Raw files are versioned.

The download links are Liferay portlet URLs (documentID + portlet instance); they are read from the publication page
by table number and checked against the file name ELSTAT sends (Content-Disposition). SHA-256 in SOURCE.md.

Saves to data/raw/ellada/elstat_census2001_timeline/.

Usage: .venv\\Scripts\\python.exe pipeline/download_elstat_greece_census2001_timeline.py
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

PAGE = "https://www.statistics.gr/el/statistics/-/publication/SAM03/2001"
REUSE = "https://www.statistics.gr/en/pneumatika-diakaiomata-kai-epanachresimopoiese-stoicheion"
OUT_DIR = schema.RAW_DIR / "ellada" / "elstat_census2001_timeline"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
# table number on the page (Greek capital letters) -> file name ELSTAT sends
TABLES = {
    "Μ02": "A1602_SAM03_TB_DC_00_2001_M02_F_GR.xls",
    "Μ17": "A1602_SAM03_TB_DC_00_2001_M17_F_GR.xls",
    "Μ28": "A1602_SAM03_TB_DC_00_2001_M28_F_GR.xls",
}

SOURCE_MD = """# ELSTAT — 2001 Population and Housing Census, demographic characteristics (timeline)

- **Publisher**: Hellenic Statistical Authority (ELSTAT), www.statistics.gr.
- **Reference date**: census of 18 March 2001, resident (μόνιμος) population; reference year 2001.
- **Download date**: {date}
- **Licence**: ELSTAT "Copyright and reuse of data" ({reuse}, Copyright_Reuse_Policy_EN.pdf): the statistical data
  published on ELSTAT's website can be reused, for commercial and non-commercial purposes, without payment or
  written licence, provided the source is indicated and any modification of the data or text, including
  translation, is stated clearly to the end user, together with the fact that ELSTAT bears no responsibility for the
  result of the modification. The map shows the tables re-arranged (sex and age totals only, nomoi summed into
  NUTS 2 / NUTS 3 regions, Greek citizenship from Μ17 and foreign citizenships from Μ28 in one breakdown) and the
  category names translated into English by this project. Raw files are versioned.
- **Source page**: {page} (publication "Δημογραφικά χαρακτηριστικά / 2001", section "Πίνακας"; the tables exist in
  Greek only). The download links are portlet URLs with a `documentID`; each one is listed below.
- **Tables**:
  - Μ02. Μόνιμος πληθυσμός κατά φύλο και ομάδες ηλικιών. Σύνολο Ελλάδος, Γεωγραφικές ζώνες (NUTS I), περιφέρειες
    (NUTS II), νομοί, δήμοι/κοινότητες και δημοτικά/κοινοτικά διαμερίσματα (resident population by sex and age
    group; used for the composition of the regions and the totals).
  - Μ17. Μόνιμος πληθυσμός ελληνικής και ξένης υπηκοότητας κατά φύλο. Σύνολο Ελλάδος, γεωγραφικά διαμερίσματα και
    νομοί (resident population of Greek and foreign citizenship by sex).
  - Μ28. Μόνιμος πληθυσμός. Αλλοδαποί κατά υπηκοότητα και ομάδες ηλικιών. Σύνολο χώρας και νομοί (foreigners by
    citizenship and age group).
- **Files**:
{files}
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_elstat_greece_census2001_timeline.py`.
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
