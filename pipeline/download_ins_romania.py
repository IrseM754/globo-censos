"""Download the Romanian 2021 census tables on ethnicity, mother tongue and religion (INS, RPL 2021, final results).

Tables 2.02, 2.03 and 2.04 of the "Rezultate definitive" page of recensamantromania.ro (INS, Institutul
National de Statistica). Each workbook has two sheets: x.1 country / macroregions / development regions
(NUTS2) / counties (NUTS3) and x.2 counties / municipalities, towns and communes (LAU).

The INS servers (recensamantromania.ro, insse.ro) reset every connection from this machine (checked
2026-11-19 with curl, requests and a browser), so the script first tries the official URL and, if that
fails, takes the Internet Archive capture of that same URL (raw bytes, `id_` mode). The capture is
accepted only if its SHA-1 equals the content digest the Archive has recorded for that URL in every
capture since 2023 (EXPECTED_SHA1 below, base32 as in the CDX index), i.e. the file the INS has been
serving unchanged. Which route was used is written to SOURCE.md.

Licence: no reuse licence found (the INS site could not be read); treated as unclear (CLAUDE.md): data
shown citing the source, raw workbooks not versioned (.gitignore), permission request listed for Phase 7.

Usage: python download_ins_romania.py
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

PAGE = "https://www.recensamantromania.ro/rezultate-rpl-2021/rezultate-definitive/"
BASE = "https://www.recensamantromania.ro/wp-content/uploads/2023/06/"
# file -> (Archive capture timestamp, SHA-1 content digest in base32 as recorded by the Archive CDX index)
FILES = {
    "Tabel-2.02.1-si-Tabel-2.02.2.xlsx": ("20260702143447", "GOKKWVK4RWKAZ7DQ3O4I6J5L4O74NFE3"),
    "Tabel-2.03.1-si-Tabel-2.03.2.xlsx": ("20260719115919", "MUIRB4YHH52VITFC76EOYB6BOGDZJWES"),
    "Tabel-2.04.1-si-Tabel-2.04.2.xlsx": ("20260719115919", "GSDWBVOLP2N6FYDMPD7V5LEPL424MKJK"),
}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "romania" / "ins_census2021"
UA = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# INS — Population and Housing Census 2021 (RPL 2021), final results: ethnicity, mother tongue, religion

- **Publisher**: Institutul National de Statistica (INS, National Institute of Statistics, Romania).
- **Page**: {page} ("Rezultate definitive"), tables
  2.2 "Populatia rezidenta dupa etnie", 2.3 "... dupa limba materna", 2.4 "... dupa religie"
  (macroregions, development regions, counties, municipalities, towns and communes).
- **Files** (official URL; how each was obtained in the last run):
{files}
- **Download date**: {date}
- **How**: the INS servers reset every connection from the machine running the pipeline (2026-11-19), so the
  script falls back to the Internet Archive capture of the same official URL (raw bytes) and accepts it only
  if its SHA-1 equals the content digest recorded by the Archive for that URL in all captures since 2023
  (the same file the INS has served unchanged since June 2023).
- **Licence**: no reuse licence found (the INS site could not be read). Treated as unclear (CLAUDE.md): data
  shown citing the source ("Sursa: INS, Recensamantul populatiei si locuintelor din anul 2021, date
  definitive"), raw workbooks **not versioned**, permission request listed for Phase 7.
- **Reference date**: 1 December 2021 (resident population).
- **Layout**: sheet x.1 = ROMANIA, MACROREGIUNEA 1-4 (NUTS1, not used), development regions (NUTS2) and counties
  (judete, NUTS3), by name; sheet x.2 = counties and their municipalities/towns/communes (UAT = LAU), by name
  (no codes). "-" = zero, "*" = confidential value (`valoare confidentiala`). Categories in Romanian only.
- Transform: `pipeline/transform_ins_romania.py`.
"""


def fetch(name: str, ts: str, sha1_b32: str) -> tuple[bytes, str]:
    url = BASE + name
    try:
        r = requests.get(url, headers=UA, timeout=60)
        r.raise_for_status()
        if r.content.startswith(b"PK"):
            return r.content, f"official URL {url}"
    except requests.RequestException as e:
        print(f"{name}: official URL failed ({type(e).__name__}); trying the Internet Archive")
    arch = ARCHIVE.format(ts=ts, url=url)
    r = requests.get(arch, headers=UA, timeout=300)
    r.raise_for_status()
    got = base64.b32encode(hashlib.sha1(r.content).digest()).decode()
    if got != sha1_b32:
        raise ValueError(f"{name}: archived copy SHA-1 {got} != recorded digest {sha1_b32}")
    return r.content, f"Internet Archive capture {arch} (SHA-1 {sha1_b32} = Archive digest of the official URL)"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, (ts, sha1) in FILES.items():
        content, how = fetch(name, ts, sha1)
        if not content.startswith(b"PK"):
            raise ValueError(f"{name}: not an xlsx file")
        (OUT_DIR / name).write_bytes(content)
        sha256 = hashlib.sha256(content).hexdigest()
        lines.append(f"  - `{name}` <{BASE}{name}> ({len(content)} bytes, SHA-256 {sha256}); {how}")
        print(name, len(content), "bytes", sha256)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, files="\n".join(lines), date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
