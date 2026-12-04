"""Download the Romanian 2011 census tables on ethnicity, mother tongue, religion and place / country of birth (INS,
RPL 2011, final results), for the timeline (QUESTIONS.md Q84).

Tables 8 ("Populatia stabila dupa etnie"), 10 ("... dupa limba materna") and 13 ("... dupa religie"), each for the
country, the counties, municipalities, towns and communes, published on recensamantromania.ro on 4-5 July 2013
(`wp-content/uploads/2013/07/sR_Tab_8.xls`, `sR_TAB_10.xls`, `sR_TAB_13.xls`).

Tables 8 ("Populatia pe sexe, dupa locul nasterii - judete si categorii de localitati") and 9 ("Populatia pe sexe,
dupa tara de nastere si grupa de varsta - categorii de localitati") of volume I ("Populatia stabila (rezidenta) -
structura demografica") of the final results, as republished by INS on the same site in November 2021
(`wp-content/uploads/2021/11/vol1_t8.xls`, `vol1_t9.xls`; QUESTIONS.md Q135), and table 22 of the same volume
("Populatia pe sexe, dupa cetatenie - macroregiuni, regiuni de dezvoltare si judete", `vol1_t22.xls`).

As for the 2021 tables (download_ins_romania.py), the INS servers reset every connection from this machine, so the
script first tries the official URL and, if that fails, takes the Internet Archive capture of that same URL (raw
bytes, `id_` mode), accepted only if its SHA-1 equals the digest the Archive recorded for the URL (EXPECTED_SHA1,
base32 as in the CDX index). Which route was used is written to SOURCE.md.

Licence: no reuse licence found (as for 2021): data shown citing the source, raw workbooks not versioned
(.gitignore), permission request listed for Phase 7.

Usage: .venv\\Scripts\\python.exe pipeline/download_ins_romania_census2011_timeline.py
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "http://www.recensamantromania.ro/wp-content/uploads/2013/07/"
VOLUMES = "https://www.recensamantromania.ro/wp-content/uploads/2021/11/"
FILES = {   # file: (Archive capture timestamp, expected SHA-1 in base32[, base URL if not BASE])
    "sR_Tab_8.xls": ("20130921053718", "CLGCD2TN35IUYUP7VQZKDX2DWKT7YBQY"),
    "sR_TAB_10.xls": ("20130929043145", "SX2WYGRGRF5KCRJV44G24YMNSOX3WDES"),
    "sR_TAB_13.xls": ("20130921053537", "RTKQ7MSRYSGLQ3CACDGYH437QGOBFFKK"),
    "vol1_t8.xls": ("20211231233428", "7XL7TKLDNA5KJDJKU66X2BLQN5H2DAAM", VOLUMES),
    "vol1_t9.xls": ("20211231233440", "SPU6V25QJIDN7XRUZNDP62F7QEMN2FGS", VOLUMES),
    "vol1_t22.xls": ("20211231233633", "ZXHOXNVYOVOB5BNVY2NZJBM6XMME3GEA", VOLUMES),
}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "romania" / "ins_census2011_timeline"
UA = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# INS — Population and Housing Census 2011 (RPL 2011), final results: ethnicity, mother tongue, religion, citizenship, place and country of birth (timeline)

- **Publisher**: Institutul National de Statistica (INS, National Institute of Statistics, Romania).
- **Page**: http://www.recensamantromania.ro/rezultate-2/ (final results, published 4-5 July 2013): tables
  8 "Populatia stabila dupa etnie", 10 "... dupa limba materna" and 13 "... dupa religie", each by county,
  municipality, town and commune (stable population).
- **Volume I** ("Populatia stabila (rezidenta) - structura demografica", republished by INS on the same site in
  November 2021): tables 8 "Populatia pe sexe, dupa locul nasterii - judete si categorii de localitati" (place of
  birth by county) and 9 "Populatia pe sexe, dupa tara de nastere si grupa de varsta - categorii de localitati"
  (country of birth, whole country; footnotes: the United Kingdom includes the Channel Islands and the British
  Virgin Islands; the United States include Guam, Puerto Rico, the Virgin Islands and American Samoa; China
  includes Hong Kong and Macao; Israel includes Palestine); table 22 "Populatia pe sexe, dupa cetatenie -
  macroregiuni, regiuni de dezvoltare si judete" (Romanian citizens, foreign citizens by country of citizenship,
  stateless, information not available; same footnotes for China, Israel and the United States).
- **Files** (official URL; how each was obtained in the last run):
{files}
- **Download date**: {date}
- **How**: the INS servers reset every connection from the machine running the pipeline, so the script falls back
  to the Internet Archive capture of the same official URL (raw bytes) and accepts it only if its SHA-1 equals the
  digest the Archive recorded for that URL.
- **Licence**: no reuse licence found; treated as unclear (CLAUDE.md): figures shown citing the source, raw files
  not versioned (regenerate with `pipeline/download_ins_romania_census2011_timeline.py`).
- **Reference date**: 20 October 2011 (census moment; stable population).
- **Layout**: one sheet per table; rows named (ROMANIA, county, "A. MUNICIPII SI ORASE" / "B. COMUNE" and their
  units), columns = total and categories; "-" = zero, "*" = confidential.
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_ins_romania_census2011_timeline.py`.
"""


def sha1_b32(b: bytes) -> str:
    return base64.b32encode(hashlib.sha1(b).digest()).decode()


def base(name: str) -> str:
    return (FILES[name][2:] or (BASE,))[0]


def fetch(name: str) -> tuple[bytes, str]:
    url = base(name) + name
    ts, expected = FILES[name][:2]
    try:
        r = requests.get(url, timeout=60, headers=UA)
        r.raise_for_status()
        if r.content.startswith(bytes.fromhex("d0cf11e0")):
            return r.content, "official URL"
    except requests.RequestException:
        pass
    r = requests.get(ARCHIVE.format(ts=ts, url=url), timeout=300, headers=UA)
    r.raise_for_status()
    if sha1_b32(r.content) != expected:
        raise ValueError(f"{name}: Archive capture digest {sha1_b32(r.content)} != {expected}")
    return r.content, f"Internet Archive capture {ts} (SHA-1 {expected} checked)"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        content, route = fetch(name)
        (OUT_DIR / name).write_bytes(content)
        lines.append(f"  - {base(name)}{name} — {route}; {len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()}")
        print(name, len(content), "bytes,", route)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(files="\n".join(lines), date=dt.date.today().isoformat()),
                                       encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
