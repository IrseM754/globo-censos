"""Download the Russian 2010 All-Russian Population Census (VPN-2010) tables used by the timeline (older year).

Rosstat published the final results of VPN-2010 as the volumes of its official publication. Volume 4
«Национальный состав и владение языками, гражданство» (page <http://www.gks.ru/free_doc/new_site/perepis2010/croc/vol4pdf-m.html>)
has one Excel file per table, plus a recalculation for Moscow and Moscow Oblast in their boundaries of 1 July 2012
(the "_M" files, «Итоги ВПН-2010 по г. Москве и Московской области (в границах на 1 июля 2012г.)»):

  pub-04-04.xlsx / pub-04-04_M.xlsx  Table 4 «Население по национальности и владению русским языком по субъектам
                                     Российской Федерации» (every nationality, by federal subject)
  pub-04-09.rar  / pub-04-09_M.rar   Table 9 «Население наиболее многочисленных национальностей по родному языку по
                                     субъектам Российской Федерации» (one workbook per subject inside a RAR archive)
  pub-04-18.xlsx / pub-04-18_M.xlsx  Table 18 «Население по гражданству и возрастным группам по субъектам Российской
                                     Федерации» (citizenship by country, one block per subject)

As for the 2020 census (download_rosstat_vpn2020.py), rosstat.gov.ru (where www.gks.ru now redirects) resets the
connection or presents a certificate of a Russian CA that this system does not trust; the TLS check is never
skipped. The script first tries the official URL and, if that fails, takes the Internet Archive capture of the
same official URL (raw bytes, `id_` mode). Either copy is accepted only if its SHA-1 equals the content digest the
Archive's CDX index records for that URL (EXPECTED below, base32): every capture of each file has that same digest
(checked 2026-12-02), i.e. the files were never replaced after publication.

Polite use of the Archive: a generic User-Agent, a pause between files, and on HTTP 429 or 5xx at most 3 rounds
with waits of minutes.

Licence: no explicit licence (the census pages only carry the Rosstat copyright notice), as for the 2020 census:
the figures are shown citing Rosstat and the raw files are not versioned (.gitignore); regenerate them with this
script. Asking Rosstat for permission is left for Phase 7.

Usage: python download_rosstat_russia_vpn2010_timeline.py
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

VOLUME4 = "http://www.gks.ru/free_doc/new_site/perepis2010/croc/vol4pdf-m.html"
# Where the files were published (the URL the Archive captured) and where Rosstat serves the same path today.
PUBLISHED = "http://www.gks.ru/free_doc/new_site/perepis2010/croc/Documents/Vol4/"
OFFICIAL = "https://rosstat.gov.ru/free_doc/new_site/perepis2010/croc/Documents/Vol4/"
# file -> (Archive capture timestamp, SHA-1 digest in base32 from the CDX index, table)
FILES = {
    "pub-04-04.xlsx": ("20130724092059", "XDF5B5DDXTMBWP2KHPNSMXYIXT77FZ5A",
                       "Table 4 «Население по национальности и владению русским языком по субъектам Российской Федерации»"),
    "pub-04-04_M.xlsx": ("20160409054746", "B7DUQZMOGCSKWZF4CGLLWMF2LYPTEZIG",
                         "Table 4, Moscow and Moscow Oblast in their boundaries of 1 July 2012"),
    "pub-04-09.rar": ("20130724150117", "GRYUHVRUTIH7OUJIUPXBKYIL7XHPFRRN",
                      "Table 9 «Население наиболее многочисленных национальностей по родному языку по субъектам "
                      "Российской Федерации» (RAR archive, one workbook per subject)"),
    "pub-04-09_M.rar": ("20160409054641", "YTH2FSNL3BLVJNL3DQXI32LEOLGRHWLI",
                        "Table 9, Moscow and Moscow Oblast in their boundaries of 1 July 2012 (RAR archive)"),
    "pub-04-18.xlsx": ("20130724074019", "DKKOJ5VL3FCCJ226UWFU323FP77JOMQN",
                       "Table 18 «Население по гражданству и возрастным группам по субъектам Российской Федерации»"),
    "pub-04-18_M.xlsx": ("20160409052123", "73NQIF3OTLQ27FPKV2IXVHLS4IBEZR4X",
                         "Table 18, Moscow and Moscow Oblast in their boundaries of 1 July 2012"),
}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "russia" / "rosstat_vpn2010_timeline"
UA = {"User-Agent": "census-globe-pipeline"}
PAUSE = 6                    # seconds between files
BACKOFF = (120, 300)         # waits (seconds) before the 2nd and 3rd round after HTTP 429 / 5xx
SIGNATURES = (b"PK", b"Rar!")

SOURCE_MD = """# Rosstat — All-Russian Population Census 2010 (VPN-2010): nationality, mother tongue, citizenship (timeline)

- **Publisher**: Federal State Statistics Service (Rosstat, Федеральная служба государственной статистики).
- **Publication**: «Итоги Всероссийской переписи населения 2010 года», Volume 4 «Национальный состав и владение
  языками, гражданство» <{v4}>, final results. The "_M" files are Rosstat's recalculation for Moscow and Moscow
  Oblast in their boundaries of 1 July 2012 («Итоги ВПН-2010 по г. Москве и Московской области (в границах на
  1 июля 2012г.)», on the same page), i.e. after the enlargement of Moscow, as the map's boundaries.
- **Files** (Excel workbooks / RAR archives of workbooks, Russian; official URL, archive URL and how each was
  obtained in the last run):
{files}
- **Tables used**:
  - Table 4 «Население по национальности и владению русским языком по субъектам Российской Федерации» — column 1
    «Численность лиц соответствующей национальности» (all ages, both sexes; column 2, Russian-language
    proficiency, is not used). Per subject: total, «Указавшие национальную принадлежность» broken down into every
    nationality (sub-groups, indented one level deeper, are counted inside the nationality above them), «Указавшие
    другие ответы о национальной принадлежности (не перечисленные выше)», and «Лица, в переписных листах которых не
    указана национальная принадлежность».
  - Table 9 «Население наиболее многочисленных национальностей по родному языку по субъектам Российской
    Федерации» — one workbook per subject: for the people who stated a nationality and for those who did not,
    «Указавшие родной язык» broken down into Russian, the languages of the subject's most numerous nationalities
    and «другой язык», plus «Не указавшие родной язык».
  - Table 18 «Население по гражданству и возрастным группам по субъектам Российской Федерации» — column «Всего»
    (all ages). Per subject: «Указавшие гражданство» (граждане России; иностранные граждане by country, grouped
    as стран СНГ / стран Европы / стран Азии / стран Америки with «других стран …» residuals, стран Африки,
    прочих стран мира; Без гражданства) and «Не указавшие гражданство».
- **Download date**: {date}
- **How**: rosstat.gov.ru (where www.gks.ru now redirects) resets the connection or presents a certificate of a
  Russian CA that the machine running the pipeline does not trust (TLS verification is never skipped), so the
  script falls back to the Internet Archive capture of the official URL (raw bytes) and accepts any copy only if
  its SHA-1 equals the content digest recorded by the Archive for that URL (the same digest in every capture).
- **Licence**: not stated (the census pages only carry the Rosstat copyright notice; no terms of use could be
  reached). As for the 2020 census and the other sources without a clear licence (CLAUDE.md), the figures are shown
  citing "Rosstat, All-Russian Population Census 2010" and the raw files are not versioned (regenerate with
  `pipeline/download_rosstat_russia_vpn2010_timeline.py`); asking Rosstat for permission is left for Phase 7.
- **Reference date**: 14 October 2010, 00:00 (the census was held from 14 to 25 October 2010); permanent population.
- **Notes**: methodological explanations in `metod4.pdf` on the Volume 4 page (not downloaded). Arkhangelsk Oblast
  is published including the Nenets Autonomous Okrug (and the okrug on its own); the oblast without the okrug,
  which is the map's unit, is not published in these tables.
- Transform: `pipeline/transform_rosstat_russia_vpn2010_timeline.py`.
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
    url = OFFICIAL + name
    try:
        r = requests.get(url, headers=UA, timeout=30)
        r.raise_for_status()
        if sha1_b32(r.content) == digest:
            return r.content, f"official URL {url} (SHA-1 {digest} = Archive digest)"
        print(f"{name}: the official URL serves other content (SHA-1 {sha1_b32(r.content)}); using the Archive copy")
    except requests.RequestException as e:
        print(f"{name}: official URL failed ({type(e).__name__}); trying the Internet Archive")
    arch = ARCHIVE.format(ts=ts, url=PUBLISHED + name)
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
        if not content.startswith(SIGNATURES):
            raise ValueError(f"{name}: not an xlsx/rar file")
        (OUT_DIR / name).write_bytes(content)
        sha256 = hashlib.sha256(content).hexdigest()
        lines.append(f"  - `{name}` — {table}. Official URL <{PUBLISHED}{name}> (today {OFFICIAL}{name}); archive URL "
                     f"<{ARCHIVE.format(ts=ts, url=PUBLISHED + name)}>; {len(content)} bytes, SHA-256 {sha256}; "
                     f"obtained from the {how}")
        print(name, len(content), "bytes", sha256)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(v4=VOLUME4, files="\n".join(lines), date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
