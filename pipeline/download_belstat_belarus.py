"""Download the Belarus 2019 census bulletins on nationality and language (Belstat, census of 4 October 2019).

Two statistical bulletins of the National Statistical Committee of the Republic of Belarus (Belstat), linked
from the page "Itogi perepisi naseleniya Respubliki Belarus 2019 goda" (results of the 2019 census):

  471b4693ab545e3c40d206338ff4ec9e.pdf  "Obshchaya chislennost naseleniya, chislennost naseleniya po vozrastu i
      polu, sostoyaniyu v brake, urovnyu obrazovaniya, natsionalnostyam, yazyku, istochnikam sredstv k
      sushchestvovaniyu po Respublike Belarus" (bulletin index_17853). Used: page 44, use of Belarusian and
      Russian as mother tongue and as the language usually spoken at home, by oblast and Minsk city.
  df5842f32b1b8a711043f8f54856f5c8.pdf  "Natsionalny sostav naseleniya Respubliki Belarus" (bulletin index_18089).
      Used: page 7, nationality by oblast and Minsk city (the 29 most numerous nationalities).

The Belstat servers (belstat.gov.by, census.belstat.gov.by) reset every connection from this machine
(checked 2026-11-23 with curl), so, as for Romania, the script first tries the official URL and, if that
fails, takes the Internet Archive capture of that same URL (raw bytes, `id_` mode), accepted only if its
SHA-1 equals the content digest the Archive has recorded for that URL in every capture from 2020 to
November 2026 (EXPECTED below, base32 as in the CDX index), i.e. the file Belstat still serves unchanged.

Licence: the Belstat site states "Информация, размещенная на сайте, является общедоступной. При ее
использовании ссылка на источник обязательна." (the information on the site is publicly available; citing
the source is mandatory). The PDFs (~2.7 MB) are nevertheless not versioned (.gitignore), as for the other
census PDFs/workbooks: regenerate them with this script.

Usage: python download_belstat_belarus.py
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

RESULTS_PAGE = ("https://www.belstat.gov.by/ofitsialnaya-statistika/makroekonomika-i-okruzhayushchaya-sreda/"
                "perepis-naseleniya/perepis-naseleniya-2019/itogi-perepisi-naseleniya-respubliki-belarus-2019-goda/")
BULLETIN = "https://www.belstat.gov.by/ofitsialnaya-statistika/publications/izdania/public_bulletin/index_{}/"
BASE = "https://www.belstat.gov.by/upload/iblock/"
# file (path under BASE) -> (bulletin page id, Archive capture timestamp, SHA-1 digest in base32 from the CDX index)
FILES = {
    "471/471b4693ab545e3c40d206338ff4ec9e.pdf": ("17853", "20261009045625", "IHYZN3BMVP6YRVKMKGFUX2KPUMILEL6N"),
    "df5/df5842f32b1b8a711043f8f54856f5c8.pdf": ("18089", "20261103190016", "LMIEE5YWSTL25WRNHG4T3C5G5OPVC525"),
}
ARCHIVE = "https://web.archive.org/web/{ts}id_/{url}"
OUT_DIR = schema.RAW_DIR / "belarus" / "belstat_census2019"
UA = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Belstat — Population Census of the Republic of Belarus 2019: nationality and language by oblast

- **Publisher**: National Statistical Committee of the Republic of Belarus (Belstat, Национальный статистический
  комитет Республики Беларусь).
- **Results page**: {page} ("Итоги переписи населения Республики Беларусь 2019 года").
- **Files** (statistical bulletins, Russian; official URL, bulletin page and how each was obtained in the last run):
{files}
- **Tables used**:
  - `df5842f32b1b8a711043f8f54856f5c8.pdf` («Национальный состав населения Республики Беларусь»), page 7:
    «Национальный состав населения Республики Беларусь в разрезе областей и г.Минска» — persons, all population,
    total and the 29 most numerous nationalities («из них:»), Republic, 6 oblasts and Minsk city.
  - `471b4693ab545e3c40d206338ff4ec9e.pdf` («Общая численность населения ... по Республике Беларусь»), page 44:
    «Распределение населения по использованию белорусского и русского языков по областям и г.Минску» —
    persons, all population: total, Belarusian / Russian as mother tongue («родного языка») and as the language
    usually spoken at home («языка, на котором обычно разговаривают дома»).
- **Download date**: {date}
- **How**: the Belstat servers reset every connection from the machine running the pipeline (2026-11-23), so the
  script falls back to the Internet Archive capture of the same official URL (raw bytes) and accepts it only if
  its SHA-1 equals the content digest recorded by the Archive for that URL in all its captures from 2020 to
  November 2026 (the same file Belstat has served unchanged since the bulletins were published in 2020).
- **Licence**: the Belstat site states «Информация, размещенная на сайте, является общедоступной. При ее
  использовании ссылка на источник обязательна» (publicly available information; citing the source is
  mandatory). Shown citing "Belstat, Population Census of the Republic of Belarus 2019". PDFs not versioned
  (regenerate with `pipeline/download_belstat_belarus.py`).
- **Reference date**: 4 October 2019 (census day); permanently resident population.
- **Notes from the bulletins** (methodological explanations): nationality and language were recorded as stated by
  the respondent (self-identification; children's by their parents); in some tables the total is not the sum of
  the items because of non-response; only the most numerous nationalities are listed.
- Transform: `pipeline/transform_belstat_belarus.py` (text extracted with xpdf `pdftotext -table`).
"""


def fetch(name: str, ts: str, sha1_b32: str) -> tuple[bytes, str]:
    url = BASE + name
    try:
        r = requests.get(url, headers=UA, timeout=60)
        r.raise_for_status()
        if r.content.startswith(b"%PDF"):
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
    for name, (page, ts, sha1) in FILES.items():
        content, how = fetch(name, ts, sha1)
        if not content.startswith(b"%PDF"):
            raise ValueError(f"{name}: not a PDF file")
        (OUT_DIR / Path(name).name).write_bytes(content)
        sha256 = hashlib.sha256(content).hexdigest()
        lines.append(f"  - `{Path(name).name}` <{BASE}{name}> (bulletin page {BULLETIN.format(page)}; "
                     f"{len(content)} bytes, SHA-256 {sha256}); {how}")
        print(name, len(content), "bytes", sha256)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=RESULTS_PAGE, files="\n".join(lines), date=dt.date.today().isoformat()),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
