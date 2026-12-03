"""Download the Russian 2020 census (VPN-2020, held October 2021) table of population by place of birth.

Volume 6 «Миграция населения» (https://rosstat.gov.ru/vpn/2020/Tom6_Migraciya_naseleniya):
  Tom6_tab1_VPN-2020.xlsx  Table 1 «Население по месту рождения и месту проживания на территории Российской
                           Федерации по субъектам Российской Федерации» — one sheet; columns = subject of
                           residence, rows = territory of birth (Russian Federation and its subjects, every foreign
                           country listed, «другие страны мира», «Территория не указана»).

As in pipeline/download_rosstat_vpn2020.py: rosstat.gov.ru resets the connection or presents a certificate of a
Russian CA that this system does not trust (the TLS check is never skipped), so the script first tries the official
URL and, if that fails, takes the Internet Archive capture of that same URL (raw bytes, `id_` mode), accepted only
if its SHA-1 equals the content digest the Archive's CDX index records for that URL (EXPECTED below, base32): the
same digest in every capture from November 2022 to March 2026, i.e. the file Rosstat has served unchanged.

Licence: none stated (only «© Федеральная служба государственной статистики»); like the other Rosstat files the
workbook is not versioned (regenerate with this script) and figures are shown citing Rosstat.

Usage: python download_rosstat_vpn2020_birthplace.py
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

BASE = "https://rosstat.gov.ru/storage/mediabank/"
VOLUME6 = "https://rosstat.gov.ru/vpn/2020/Tom6_Migraciya_naseleniya"
# file -> (Archive capture timestamp, SHA-1 digest in base32 from the CDX index)
FILES = {"Tom6_tab1_VPN-2020.xlsx": ("20260303012704", "ZSVV7K5HY3FVW7JIKJE7P4Z3MQROJ67N")}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "russia" / "rosstat_vpn2020_birthplace"
UA = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}

SOURCE_MD = """# Rosstat — All-Russian Population Census 2020 (VPN-2020, October 2021): population by place of birth

- **Publisher**: Federal State Statistics Service (Rosstat, Федеральная служба государственной статистики).
- **Page**: Volume 6 «Миграция населения» <{v6}> (final results, file dated 31.12.2022).
- **Files** (Excel workbook, Russian; official URL and how it was obtained in the last run):
{files}
- **Table used**: Table 1 «Население по месту рождения и месту проживания на территории Российской Федерации по
  субъектам Российской Федерации» (one sheet «таб. 1»). Columns: «Всего» and every federal district / federal
  subject of residence. Rows: «Все население» (total) = «Российская Федерация» (born in Russia; broken down into
  federal districts and subjects of birth, plus «Субъект Российской Федерации не указан») + «Зарубежные страны»
  (born abroad; broken down into 45 named countries and «другие страны мира») + «Территория не указана»
  (territory of birth not stated). Both sums are checked by the transform for every subject read.
- **Download date**: {date}
- **How**: rosstat.gov.ru resets the connection or presents a certificate from a Russian CA that the machine
  running the pipeline does not trust (TLS verification is never skipped), so the script falls back to the
  Internet Archive capture of the same official URL (raw bytes) and accepts it only if its SHA-1 equals the
  content digest recorded by the Archive for that URL in all its captures from November 2022 to March 2026.
- **Licence**: not stated (the volume pages only carry «© 1999—2026 Copyright Федеральная служба государственной
  статистики»). As for the other Rosstat files (CLAUDE.md, sources without a clear licence), the figures are shown
  citing "Rosstat, All-Russian Population Census 2020" and the workbook is **not versioned** (regenerate with
  `pipeline/download_rosstat_vpn2020_birthplace.py`); asking Rosstat for permission is left for Phase 7.
- **Reference date**: 1 October 2021 (census held 15 October – 14 November 2021, reference 00:00 on 1 October
  2021; called "2020" after its original, postponed date); permanent population.
- **Notes**: the methodological explanations are in `Tom6_met_VPN-2020.pdf` on the Volume 6 page (not downloaded).
  Rosstat counts births in the Republic of Crimea and Sevastopol under «Российская Федерация» (rows of the
  Southern Federal District) and lists «Абхазия» and «Южная Осетия» among the foreign countries; both are kept
  as published (the map shows the categories exactly as Rosstat prints them).
- Transform: `pipeline/transform_rosstat_vpn2020_birthplace.py`.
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
        SOURCE_MD.format(v6=VOLUME6, files="\n".join(lines), date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
