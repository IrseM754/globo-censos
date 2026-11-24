"""Download the 2022 Population Census of Armenia (Armstat), section 5 "Ethnic structure, fluency in languages and
religious belief of permanent population", for Yerevan city and each of the 10 marzes, plus the national section 5
in Armenian and English (the source of the English category labels).

Where the tables are:
  - The English pages "Figures of marz of ..." of the 2022 census (https://www.armstat.am/en/?nid=945..957) list no
    files; the Armenian pages (https://www.armstat.am/am/?nid=<n>) list one .7z archive per section of the marz
    publication under ../file/doc/<id>.7z. The section-5 archive is recognised by its content (it holds
    "table 5.1"), not by its position on the page. When a page links two section-5 archives (Ararat, nid 947) the
    one with the highest id (the latest upload) is kept and the other is recorded in SOURCE.md.
  - National section 5: publication "The Results of 2022 Population Census of RA"
    (https://www.armstat.am/en/?nid=82&id=2623): ../file/article/sector_5.7z (Armenian) and section_5.7z (English).
    These national tables are only used to pair each Armenian label with Armstat's own English label (same rows
    and columns in both editions); their figures are not used.

Licence: the Armstat website states "By using the website, please refer to Statistical Committee RA. All rights
reserved." -> no open licence: the figures are shown citing Armstat and the raw archives are NOT versioned
(CLAUDE.md, sources without a clear licence); this script regenerates them. SHA-256 recorded in SOURCE.md.

Saves to data/raw/armenia/armstat_census2022/:
  marz_<nid>.7z (11 archives), national_hy.7z, national_en.7z, pages/am_<nid>.html (the listing pages, as-is),
  SOURCE.md.

Requires 7-Zip (C:\\Program Files\\7-Zip\\7z.exe or `7z` on PATH) to recognise the section-5 archives.

Usage: python download_armstat_armenia.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.armstat.am"
OUT_DIR = schema.RAW_DIR / "armenia" / "armstat_census2022"
HEADERS = {"User-Agent": "census-globe-pipeline"}
# nid of the Armenian page "Figures of ..." of the 2022 census -> unit (English name used in the transform).
MARZ_PAGES = {
    945: "Yerevan",
    946: "Aragatsotn",
    947: "Ararat",
    948: "Armavir",
    949: "Gegharkunik",
    950: "Lori",
    951: "Kotayk",
    952: "Shirak",
    953: "Syunik",
    956: "Vayots Dzor",
    957: "Tavush",
}
NATIONAL = {"national_hy.7z": f"{BASE}/file/article/sector_5.7z", "national_en.7z": f"{BASE}/file/article/section_5.7z"}

SOURCE_MD = """# Armstat — 2022 Population Census of Armenia: ethnicity and religion by marz

- **Publisher**: Statistical Committee of the Republic of Armenia (Armstat).
- **Census**: 2022 Population Census of the Republic of Armenia (reference year 2022); permanent population.
- **Where**: Armenian pages "ՀՀ ... մարզի ցուցանիշները" (Figures of marz of ...) of the 2022 census,
  `https://www.armstat.am/am/?nid=<nid>` (nid 945 = Yerevan city, 946-957 = the 10 marzes); the English pages
  list no files. Each page links one .7z per section; section 5 = "Ethnic structure, fluency in languages and
  religious belief of permanent population" (tables 5.1 ethnicity × age, 5.2 ethnicity × mother tongue
  "language of own ethnicity / other", 5.3 fluency in other languages, 5.4 education, 5.5 ethnicity × religion;
  labels in Armenian).
- **National tables used only for the English labels**: publication "The Results of 2022 Population Census of RA",
  https://www.armstat.am/en/?nid=82&id=2623 (section 5 in Armenian `sector_5.7z` and English `section_5.7z`).
- **Download date**: {date}
- **Licence**: no open licence. The website states "By using the website, please refer to Statistical Committee
  RA" and "All rights reserved". The figures are shown citing Armstat; **these files are not versioned**
  (CLAUDE.md: sources without a clear licence), regenerate them with `pipeline/download_armstat_armenia.py`.
  Asking Armstat for permission is left to Phase 7.
- **Files**:
{files}
{notes}
- **Transform**: `pipeline/transform_armstat_armenia.py`.
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=300)
    r.raise_for_status()
    return r.content


def seven_zip() -> str:
    for cand in (r"C:\Program Files\7-Zip\7z.exe", shutil.which("7z")):
        if cand and Path(cand).is_file():
            return cand
    raise FileNotFoundError("7-Zip not found (C:\\Program Files\\7-Zip\\7z.exe or 7z on PATH)")


def is_section5(z: str, content: bytes) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "a.7z"
        p.write_bytes(content)
        listing = subprocess.run([z, "l", str(p)], capture_output=True, text=True, encoding="utf-8",
                                 errors="replace").stdout
    return re.search(r"table 5\.1(?!\d)", listing, re.I) is not None


def main() -> int:
    z = seven_zip()
    (OUT_DIR / "pages").mkdir(parents=True, exist_ok=True)
    lines, notes = [], []

    def save(name: str, content: bytes, url: str) -> None:
        (OUT_DIR / name).write_bytes(content)
        lines.append(f"  - `{name}` — {url} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        print(name, len(content), "bytes")

    for nid, unit in MARZ_PAGES.items():
        page_url = f"{BASE}/am/?nid={nid}"
        page = get(page_url)
        save(f"pages/am_{nid}.html", page, page_url)
        ids = sorted({int(m) for m in re.findall(rb"file/doc/(\d+)\.7z", page)})
        found = []
        for i in ids:
            url = f"{BASE}/file/doc/{i}.7z"
            content = get(url)
            if is_section5(z, content):
                found.append((i, url, content))
        if not found:
            raise ValueError(f"{unit} (nid {nid}): no section-5 archive among {ids}")
        i, url, content = found[-1]
        save(f"marz_{nid}.7z", content, url)
        if len(found) > 1:
            notes.append(f"  - {unit} (nid {nid}) links {len(found)} section-5 archives "
                         f"({', '.join(str(f[0]) for f in found)}); the latest upload ({i}) is used.")
    for name, url in NATIONAL.items():
        save(name, get(url), url)

    note_block = ("- **Notes**:\n" + "\n".join(notes)) if notes else ""
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(date=dt.date.today().isoformat(), files="\n".join(lines), notes=note_block),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
