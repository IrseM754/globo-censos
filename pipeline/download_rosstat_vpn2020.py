"""Download the Russian 2020 All-Russian Population Census (VPN-2020, held in October 2021) tables used by the map.

Rosstat publishes the final results as Excel workbooks, one page per volume ("Том"):

  Volume 5 «Национальный состав и владение языками» (https://rosstat.gov.ru/vpn/2020/Tom5_Nacionalnyj_sostav_i_vladenie_yazykami)
    Tom5_tab1_VPN-2020.xlsx  Table 1 «Национальный состав населения» — one sheet per federal subject
                             (and the Russian Federation): every nationality, urban/rural, by sex.
    Tom5_tab6_VPN-2020.xlsx  Table 6 «Население по родному языку» — one sheet per federal subject: every mother
                             tongue, urban/rural.
  Volume 4 «Гражданство» (https://rosstat.gov.ru/vpn/2020/Tom4_Grazhdanstvo)
    Tom4_tab2_VPN-2020.xlsx  Table 2 «Население по гражданству и возрастным группам по субъектам Российской
                             Федерации» (citizenship by country, one block per subject).

rosstat.gov.ru resets the connection or presents a certificate of a Russian CA that this system does not trust
(checked 2026-11-23; the TLS check is never skipped), so, as for Belarus, the script first tries the official URL
and, if that fails, takes the Internet Archive capture of that same URL (raw bytes, `id_` mode), accepted only if
its SHA-1 equals the content digest the Archive's CDX index records for that URL (EXPECTED below, base32): the
same digest in every capture from September 2023 to October 2026, i.e. the file Rosstat still serves unchanged.
(Earlier captures, December 2022 to mid-2023, hold the first editions, which Rosstat replaced.)

Licence: no explicit licence is stated on the volume pages (archived copy of 29 Oct 2026: only "© 1999—2026
Copyright Федеральная служба государственной статистики"; the site's terms page could not be reached or found in
the Archive). Following CLAUDE.md for sources without a clear licence, the figures are shown citing Rosstat and the
workbooks (~3.5 MB) are not versioned (.gitignore): regenerate them with this script. Asking Rosstat for
permission is left for Phase 7.

Usage: python download_rosstat_vpn2020.py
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

BASE = "https://rosstat.gov.ru/storage/mediabank/"
VOLUME5 = "https://rosstat.gov.ru/vpn/2020/Tom5_Nacionalnyj_sostav_i_vladenie_yazykami"
VOLUME4 = "https://rosstat.gov.ru/vpn/2020/Tom4_Grazhdanstvo"
# file -> (volume page, Archive capture timestamp, SHA-1 digest in base32 from the CDX index)
FILES = {
    "Tom5_tab1_VPN-2020.xlsx": (VOLUME5, "20261010081448", "OUB33VHEZFPAHQSGZRT2F4PXR34Z3IOX"),
    "Tom5_tab6_VPN-2020.xlsx": (VOLUME5, "20261031152210", "UZP7OYPURVFNSZSXWX4U2HKFNDZP4QV2"),
    "Tom4_tab2_VPN-2020.xlsx": (VOLUME4, "20260219171913", "2EQ35AFWLX6ZYBUA7ZYIG3KLX6NHUOWL"),
}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "russia" / "rosstat_vpn2020"
UA = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Rosstat — All-Russian Population Census 2020 (VPN-2020, October 2021): nationality, mother tongue, citizenship

- **Publisher**: Federal State Statistics Service (Rosstat, Федеральная служба государственной статистики).
- **Pages**: Volume 5 «Национальный состав и владение языками» <{v5}>; Volume 4 «Гражданство» <{v4}>
  (final results, files dated 31.12.2022).
- **Files** (Excel workbooks, Russian; official URL and how each was obtained in the last run):
{files}
- **Tables used**:
  - `Tom5_tab1_VPN-2020.xlsx` — Table 1 «Национальный состав населения»: one sheet per federal subject; column
    «Городское и сельское население / мужчины и женщины» (all population, both sexes). Rows: «Все население»
    (total), «Указавшие национальную принадлежность» (stated a nationality) broken down into every nationality
    (indent level 1; the sub-groups at indent level 2 are counted inside the nationality above them),
    «Указавшие другие ответы о национальной принадлежности», «Нет национальной принадлежности», and «Лица, в
    переписных листах которых национальная принадлежность не указана» (not stated).
  - `Tom5_tab6_VPN-2020.xlsx` — Table 6 «Население по родному языку»: one sheet per federal subject; column
    «Городское и сельское население». Rows: «Указавшие родной язык» (stated a mother tongue) and every language.
  - `Tom4_tab2_VPN-2020.xlsx` — Table 2 «Население по гражданству и возрастным группам по субъектам Российской
    Федерации» (citizenship): one sheet with a block per subject; column «Всего» (all ages). Rows: «Указавшие
    гражданство» (граждане России, иностранные граждане by country, Без гражданства) and «Не указавшие гражданство».
- **Download date**: {date}
- **How**: rosstat.gov.ru resets the connection or presents a certificate from a Russian CA that the machine
  running the pipeline does not trust (2026-11-23; TLS verification is never skipped), so the script falls back
  to the Internet Archive capture of the same official URL (raw bytes) and accepts it only if its SHA-1 equals
  the content digest recorded by the Archive for that URL in all its captures from September 2023 to 2026 (the
  same file Rosstat has served unchanged since then).
- **Licence**: not stated. The volume pages (archived copy of 29 Oct 2026) only carry «© 1999—2026 Copyright
  Федеральная служба государственной статистики»; no terms-of-use page could be reached. As for the other
  sources without a clear licence (CLAUDE.md), the figures are shown citing "Rosstat, All-Russian Population
  Census 2020" and the workbooks are not versioned (regenerate with `pipeline/download_rosstat_vpn2020.py`);
  asking Rosstat for permission is left for Phase 7.
- **Reference date**: 1 October 2021 (the census was held from 15 October to 14 November 2021, with reference
  to 00:00 on 1 October 2021; it is called "2020" after its original, postponed date); permanent population.
- **Notes**: the methodological explanations are in `Tom5_met_VPN-2020.pdf` on the Volume 5 page (not downloaded).
  Table 1 publishes 16,594,759 people whose census form
  has no nationality (of whom 7,004,052 refused to answer the question) as their own row; they are kept as a
  category, never redistributed.
- Transform: `pipeline/transform_rosstat_vpn2020.py`.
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
    for i, (name, (page, ts, sha1)) in enumerate(FILES.items()):
        if i:
            time.sleep(5)  # be gentle with the Archive (it answers 429 to bursts)
        content, how = fetch(name, ts, sha1)
        if not content.startswith(b"PK"):
            raise ValueError(f"{name}: not an xlsx file")
        (OUT_DIR / name).write_bytes(content)
        sha256 = hashlib.sha256(content).hexdigest()
        lines.append(f"  - `{name}` <{BASE}{name}> (page {page}; {len(content)} bytes, SHA-256 {sha256}); {how}")
        print(name, len(content), "bytes", sha256)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(v5=VOLUME5, v4=VOLUME4, files="\n".join(lines), date=dt.date.today().isoformat()),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
