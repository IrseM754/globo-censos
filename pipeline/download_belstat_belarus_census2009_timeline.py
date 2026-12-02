"""Download the Belarus 2009 population census publications used by the timeline (older year; Belstat).

Belstat published the final results of the census of 14 October 2009 on its old census pages
(http://belstat.gov.by/homep/ru/perepic/2009/itogi1.php, "Перепись населения - 2009", statistical publications),
one RAR archive (holding one PDF) per publication:

  census_2009_vol3.rar  Volume III «Национальный состав населения Республики Беларусь» (Minsk, 2011). Used:
                        table 1.1 «Национальный состав населения Республики Беларусь» (page 7: the 21 most
                        numerous nationalities by oblast and Minsk city, 2009) and table 1.2 «Динамика
                        национального состава населения Республики Беларусь, областей и г.Минска» (pages 8-23:
                        the same nationalities in the censuses of 1959-2009, of which 1999 is read).
  bul_republic.rar      Statistical bulletin «Общая численность населения, его состав по возрасту, полу,
                        состоянию в браке, уровню образования, национальностям, языку и источникам средств к
                        существованию», Republic of Belarus (2010). Used: page 25 «Распределение населения
                        Республики Беларусь, областей и г.Минска по владению белорусским и русским языками».

Those pages were replaced by the new belstat.gov.by site (the old paths now redirect to its home page) and the
Belstat servers reset every connection from this machine (as for download_belstat_belarus.py), so the script
first tries the old official URL and otherwise takes the Internet Archive capture of that same URL (raw bytes,
`id_` mode). Either copy is accepted only if its SHA-1 equals the content digest the Archive's CDX index records
for that URL (EXPECTED below, base32): every capture of each file, from 2010-2011 to 2012, has that same digest
(checked 2026-12-02), i.e. the files were never replaced after publication.

Polite use of the Archive: a generic User-Agent, a pause between files, and on HTTP 429 or 5xx at most 3 rounds
with waits of minutes.

Licence: the Belstat site states «Информация, размещенная на сайте, является общедоступной. При ее
использовании ссылка на источник обязательна» (publicly available; citing the source is mandatory), as for the
2019 census. The archives (~2.1 MB) are not versioned (.gitignore), like the 2019 bulletins: regenerate them with
this script.

Usage: python download_belstat_belarus_census2009_timeline.py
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

RESULTS_PAGE = "http://belstat.gov.by/homep/ru/perepic/2009/itogi1.php"
RESULTS_PAGE_ARCHIVE = "https://web.archive.org/web/20120501000000/" + RESULTS_PAGE
PUBLISHED = "http://belstat.gov.by/homep/ru/perepic/2009/publications/"
# file -> (Archive capture timestamp, SHA-1 digest in base32 from the CDX index, publication)
FILES = {
    "census_2009_vol3.rar": ("20111103030412", "GQ2S6MV7ZFJE4EOGO5BBAZHFGAIQ5TDU",
                             "Volume III «Национальный состав населения Республики Беларусь» (Перепись населения "
                             "2009, Minsk 2011; one PDF inside)"),
    "bul_republic.rar": ("20100917234113", "H2GD3PAPYGXR6A77FO5EMPAJLECV4IYJ",
                         "Statistical bulletin «Общая численность населения, его состав по возрасту, полу, состоянию "
                         "в браке, уровню образования, национальностям, языку и источникам средств к "
                         "существованию», Республика Беларусь (one PDF inside)"),
}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "belarus" / "belstat_census2009_timeline"
UA = {"User-Agent": "census-globe-pipeline"}
PAUSE = 6                    # seconds between files
BACKOFF = (120, 300)         # waits (seconds) before the 2nd and 3rd round after HTTP 429 / 5xx
SIGNATURE = b"Rar!"

SOURCE_MD = """# Belstat — Population Census of the Republic of Belarus 2009: nationality and language by oblast (timeline)

- **Publisher**: National Statistical Committee of the Republic of Belarus (Belstat, Национальный статистический
  комитет Республики Беларусь).
- **Results page**: {page} («Перепись населения - 2009», statistical publications; archived copy
  <{page_archive}>). The old census pages were replaced by the new belstat.gov.by site; the old paths now
  redirect to its home page.
- **Files** (RAR archives holding one PDF each, Russian with English headings; official URL, archive URL and how
  each was obtained in the last run):
{files}
- **Tables used**:
  - `census_2009_vol3.rar` → «Национальный состав населения Республики Беларусь.pdf» (Volume III, Minsk 2011):
    - table 1.1 «Национальный состав населения Республики Беларусь» (page 7) — persons, all population, total and
      the 20 most numerous nationalities, Republic, 6 oblasts and Minsk city, 2009;
    - table 1.2 «Динамика национального состава населения Республики Беларусь, областей и г.Минска» (pages 8-23,
      one page of counts per territory) — the same nationalities in the censuses of 1959, 1970, 1979, 1989, 1999
      and 2009; the 1999 column (permanent population) is used.
  - `bul_republic.rar` → «Бюллетень_Республика.pdf», page 25 «Распределение населения Республики Беларусь,
    областей и г.Минска по владению белорусским и русским языками» — persons, all population: total,
    Belarusian / Russian as mother tongue («родного языка»), as the language usually spoken at home («языка, на
    котором обычно разговаривают дома») and as another language spoken fluently (not used).
- **Not published by oblast**: citizenship (Volume III table 6.1 is for the Republic only; there is no
  country-level geometry for Belarus) and languages other than Belarusian and Russian.
- **Download date**: {date}
- **How**: the old Belstat census pages no longer exist and the Belstat servers reset every connection from the
  machine running the pipeline, so the script falls back to the Internet Archive capture of the official URL (raw
  bytes) and accepts any copy only if its SHA-1 equals the content digest recorded by the Archive for that URL
  (the same digest in every capture).
- **Licence**: the Belstat site states «Информация, размещенная на сайте, является общедоступной. При ее
  использовании ссылка на источник обязательна» (publicly available information; citing the source is
  mandatory). Shown citing "Belstat, Population Census of the Republic of Belarus 2009". Archives not versioned
  (regenerate with `pipeline/download_belstat_belarus_census2009_timeline.py`).
- **Reference date**: 14 October 2009 (moment of the count, «по состоянию на 14 октября 2009 года», Volume III
  methodological notes); permanent population. 1999 figures: the 1999 census as republished in table 1.2,
  permanent population (Volume III methodological notes).
- **Notes from Volume III** (methodological notes): nationality recorded as stated by the respondent
  (self-identification; children's by their parents); mother tongue = the language the respondent considers
  native (if in doubt, the first language learned in early childhood); language spoken at home = the language
  used in the family or in daily life; in some tables the total is not the sum of the items because of
  non-response; the 2009 coding list has 170 nationalities and 159 languages.
- Transform: `pipeline/transform_belstat_belarus_census2009_timeline.py` (text extracted with xpdf
  `pdftotext -table`, archives opened with 7-Zip).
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
        print(f"{name}: the official URL serves other content; using the Archive copy")
    except requests.RequestException as e:
        print(f"{name}: official URL failed ({type(e).__name__}); trying the Internet Archive")
    arch = ARCHIVE.format(ts=ts, url=url)
    r = get(arch, timeout=300)
    got = sha1_b32(r.content)
    if got != digest:
        raise ValueError(f"{name}: archived copy SHA-1 {got} != recorded digest {digest}")
    return r.content, f"Internet Archive capture {arch} (SHA-1 {digest} = Archive digest of the official URL)"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for i, (name, (ts, digest, what)) in enumerate(FILES.items()):
        if i:
            time.sleep(PAUSE)  # be gentle with the Archive (it answers 429 to bursts)
        content, how = fetch(name, ts, digest)
        if not content.startswith(SIGNATURE):
            raise ValueError(f"{name}: not a RAR archive")
        (OUT_DIR / name).write_bytes(content)
        sha256 = hashlib.sha256(content).hexdigest()
        lines.append(f"  - `{name}` — {what}. Official URL <{PUBLISHED}{name}>; archive URL "
                     f"<{ARCHIVE.format(ts=ts, url=PUBLISHED + name)}>; {len(content)} bytes, SHA-256 {sha256}; "
                     f"obtained from the {how}")
        print(name, len(content), "bytes", sha256)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=RESULTS_PAGE, page_archive=RESULTS_PAGE_ARCHIVE, files="\n".join(lines),
                         date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
