"""Download the Russian 2002 All-Russian Population Census (VPN-2002) tables used by the timeline (older year).

Rosstat published the final results of VPN-2002 («Итоги Всероссийской переписи населения 2002 года», 14 volumes)
on the official census site www.perepis2002.ru, one Excel workbook per table under /ct/doc/. Volume 4
«Национальный состав и владение языками, гражданство» has, by federal subject:

  TOM_04_01.xls    Table 1  «Национальный состав населения» (Russia as a whole; only the national total is used,
                            to check the sum of all subjects)
  TOM_04_03.xls    Table 3 «Население по национальности и владению русским языком по субъектам Российской
                            Федерации» (every nationality, by subject)
  TOM_04_2_08.xls  Table 15 «Население по гражданству и возрастным группам по субъектам Российской Федерации»

The 2002 census asked which languages a person speaks (Russian and any other), not a mother tongue, so Volume 4 has
no partition of the population by language (proficiency counts overlap); no language table is downloaded.

The domain perepis2002.ru expired in 2026 (it now serves the registrar's parking page) and Rosstat does not serve
the 2002 tables on rosstat.gov.ru, so the script takes the Internet Archive capture of the official URL (raw bytes,
`id_` mode). A copy is accepted only if its SHA-1 equals the content digest the Archive's CDX index records for
that URL (EXPECTED below, base32): every capture of each file from 2006 to 2026 has that same digest (checked
2026-12-03), i.e. the files were never replaced after publication. The official URL is tried first in case the
site comes back (its answer is accepted only with the same digest).

Polite use of the Archive: a generic User-Agent, a pause between files, and on HTTP 429 or 5xx at most 3 rounds
with waits of minutes.

Licence: no explicit licence (the census site only carries the Goskomstat/Rosstat copyright notice), as for the
2010 and 2020 censuses: the figures are shown citing Rosstat and the raw files should not be versioned; regenerate
them with this script. Asking Rosstat for permission is left for Phase 7.

Usage: python download_rosstat_russia_vpn2002_timeline.py
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SITE = "http://www.perepis2002.ru/"
PUBLISHED = "http://www.perepis2002.ru/ct/doc/"
# file -> (Archive capture timestamp, SHA-1 digest in base32 from the CDX index, table)
FILES = {
    "TOM_04_01.xls": ("20060331190459", "QI5YL7KFAG5Q6EEZOZ2EXA7GVHE4T474",
                      "Volume 4, Table 1 «Национальный состав населения» (Russia; used only to check the sum of "
                      "the subjects against the published national total)"),
    "TOM_04_03.xls": ("20060331190513", "MVSHEP3UU73W5OC3R36D3AFMGMHSRL5I",
                      "Volume 4, Table 3 «Население по национальности и владению русским языком по субъектам "
                      "Российской Федерации»"),
    "TOM_04_2_08.xls": ("20060108114011", "6JYKZVW3VZAX6IM7SPEV5I346WMOU7MZ",
                        "Volume 4, Table 15 «Население по гражданству и возрастным группам по субъектам Российской "
                        "Федерации»"),
}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "russia" / "rosstat_vpn2002_timeline"
UA = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
PAUSE = 6                    # seconds between files
BACKOFF = (120, 300)         # waits (seconds) before the 2nd and 3rd round after HTTP 429 / 5xx
XLS_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")   # OLE2 compound file (BIFF .xls)

SOURCE_MD = """# Rosstat — All-Russian Population Census 2002 (VPN-2002): nationality, citizenship (timeline)

- **Publisher**: Federal State Statistics Service (Rosstat; in 2002–2004 Госкомстат России), on the official census
  site <{site}>.
- **Publication**: «Итоги Всероссийской переписи населения 2002 года», Volume 4 «Национальный состав и владение
  языками, гражданство» (final results, published 2004–2005), tables as Excel workbooks under
  <{pub}>.
- **Files** (Excel 97–2003 workbooks, Russian; official URL, archive URL and how each was obtained in the last run):
{files}
- **Tables used**:
  - Table 1 «Национальный состав населения» — only the national total, to check that the subjects of Table 3 add
    up to it.
  - Table 3 «Население по национальности и владению русским языком по субъектам Российской Федерации» — column
    «Численность лиц соответствующей национальности» (the column «из них владеют русским языком» is not used).
    Per subject: total, every nationality (sub-groups, indented one level deeper, are counted inside the
    nationality above them), «Лица других национальностей (не перечисленных выше)» and «Лица, не указавшие
    национальность в переписном листе».
  - Table 15 «Население по гражданству и возрастным группам по субъектам Российской Федерации» — column «Всего»
    (all ages). Per subject: граждане России (dual citizens included), иностранные граждане (стран СНГ by
    country; других стран мира with a selection of countries listed), без гражданства, гражданство не указано.
- **Not used**: the 2002 census asked which languages a person speaks (multiple answers), not a mother tongue; the
  proficiency counts overlap and do not partition the population, so there is no language variable for 2002.
- **Download date**: {date}
- **How**: the domain perepis2002.ru expired in 2026 (registrar parking page) and rosstat.gov.ru does not serve
  the 2002 tables, so the script takes the Internet Archive capture of the official URL (raw bytes) and accepts
  any copy only if its SHA-1 equals the content digest recorded by the Archive for that URL (the same digest in
  every capture from 2006 to 2026).
- **Licence**: not stated (the census site only carries the Goskomstat/Rosstat copyright notice; no terms of use).
  As for the 2010 and 2020 censuses and the other sources without a clear licence (CLAUDE.md), the figures are
  shown citing "Rosstat, All-Russian Population Census 2002" and the raw files are not versioned (regenerate with
  `pipeline/download_rosstat_russia_vpn2002_timeline.py`); asking Rosstat for permission is left for Phase 7.
- **Reference date**: 9 October 2002, 00:00 (the census was held from 9 to 16 October 2002); permanent population.
- Transform: `pipeline/transform_rosstat_russia_vpn2002_timeline.py`.
"""


def get(url: str, timeout: int) -> requests.Response:
    """GET with at most 3 rounds on HTTP 429 / 5xx (waits of minutes between rounds)."""
    for attempt in range(len(BACKOFF) + 1):
        r = requests.get(url, headers=UA, timeout=timeout)
        if r.status_code != 429 and r.status_code < 500:
            r.raise_for_status()
            return r
        if attempt == len(BACKOFF):
            r.raise_for_status()
        print(f"  HTTP {r.status_code} from {url}; waiting {BACKOFF[attempt]} s")
        time.sleep(BACKOFF[attempt])
    raise RuntimeError("unreachable")


def sha1_b32(content: bytes) -> str:
    return base64.b32encode(hashlib.sha1(content).digest()).decode()


def fetch(name: str, ts: str, digest: str) -> tuple[bytes, str]:
    url = PUBLISHED + name
    try:
        r = requests.get(url, headers=UA, timeout=30)
        r.raise_for_status()
        if sha1_b32(r.content) == digest:
            return r.content, f"official URL {url} (SHA-1 {digest} = Archive digest)"
        print(f"{name}: the official URL serves other content (the domain's parking page); using the Archive copy")
    except requests.RequestException as e:
        print(f"{name}: official URL failed ({type(e).__name__}); trying the Internet Archive")
    arch = ARCHIVE.format(ts=ts, url=url.replace("http://www.perepis2002.ru/", "http://www.perepis2002.ru:80/"))
    r = get(arch, timeout=300)
    got = sha1_b32(r.content)
    if got != digest:
        raise ValueError(f"{name}: archived copy SHA-1 {got} != recorded digest {digest}")
    return r.content, f"Internet Archive capture {arch} (SHA-1 {digest} = Archive digest of the official URL)"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for i, (name, (ts, digest, table)) in enumerate(FILES.items()):
        if i:
            time.sleep(PAUSE)  # be gentle with the Archive (it answers 429 to bursts)
        content, how = fetch(name, ts, digest)
        if not content.startswith(XLS_SIGNATURE):
            raise ValueError(f"{name}: not an .xls file")
        (OUT_DIR / name).write_bytes(content)
        sha256 = hashlib.sha256(content).hexdigest()
        arch = ARCHIVE.format(ts=ts, url=PUBLISHED.replace("ru/", "ru:80/", 1) + name)
        lines.append(f"  - `{name}` — {table}. Official URL <{PUBLISHED}{name}>; archive URL <{arch}>; "
                     f"{len(content)} bytes, SHA-256 {sha256}; obtained from the {how}")
        print(name, len(content), "bytes", sha256)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(site=SITE, pub=PUBLISHED, files="\n".join(lines), date=dt.date.today().isoformat()),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
