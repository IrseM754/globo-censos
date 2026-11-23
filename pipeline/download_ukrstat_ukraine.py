"""Download the All-Ukrainian Population Census 2001 table "distribution of the population by nationality and
mother tongue" for Ukraine, the Autonomous Republic of Crimea, the 24 oblasts, Kyiv city and Sevastopol.

Source: State Statistics Committee of Ukraine (Derzhkomstat, today State Statistics Service of Ukraine,
Ukrstat), census website 2001.ukrcensus.gov.ua, section "Nationality and citizenship" -> "The distribution of
the population by nationality and mother tongue" (table 5.1W). The table is served as paged HTML (25
nationalities per page), one territory at a time (`k_t`), for the permanent population, total (urban+rural,
`rz=1_1`), both sexes (`rz_b=2_1`): per nationality, the total and those whose mother tongue is the language of
their nationality, Ukrainian, Russian or another language. The 2001 census is the only one held in independent
Ukraine (reference date 5 December 2001).

The regional "general results" pages (results/general/nationality/<region>/) only list the five largest
nationalities in thousands, so this full table is used instead. The census database site
(database.ukrcensus.gov.ua) did not answer from this machine (2026-11-23).

Saves every page as served (windows-1251 HTML) to data/raw/ukraine/ukrstat_census2001/
  nationality_language_<k_t>_p<offset>.html
plus a SOURCE.md with the SHA-256 of each page. Ukrstat states no reuse licence on the census site (only
"(c) 2003-2004, State Statistics Committee of Ukraine"), so, as CLAUDE.md requires for sources without a clear
licence, the raw pages are not versioned (.gitignore) and the data are shown citing the source.

Usage: python download_ukrstat_ukraine.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "http://2001.ukrcensus.gov.ua"
SELECT_PAGE = BASE + "/eng/results/nationality_population/nationality_1/"
TABLE = BASE + "/eng/results/nationality_population/nationality_1/s5/"
PAGE_SIZE = 25
# Territory codes (k_t) of the selector on SELECT_PAGE: 00 = Ukraine, then KOATUU first two digits.
TERRITORIES = {
    "00": "UKRAINE", "01": "AUTONOMOUS REPUBLIC OF CRIMEA", "05": "VINNYTSIA REGION", "07": "VOLYN' REGION",
    "12": "DNIPROPETROVS'K REGION", "14": "DONETS'K REGION", "18": "ZHYTOMYR REGION", "21": "ZAKARPATTIA REGION",
    "23": "ZAPORIZHZHIA REGION", "26": "IVANO-FRANKIVS'K REGION", "32": "KYIV REGION", "35": "KIROVOHRAD REGION",
    "44": "LUHANS'K REGION", "46": "L'VIV REGION", "48": "MYKOLAIV REGION", "51": "ODESA REGION",
    "53": "POLTAVA REGION", "56": "RIVNE REGION", "59": "SUMY REGION", "61": "TERNOPIL' REGION",
    "63": "KHARKIV REGION", "65": "KHERSON REGION", "68": "KHMEL'NYTS'KYI REGION", "71": "CHERKASY REGION",
    "73": "CHERNIVTSI REGION", "74": "CHERNIHIV REGION", "80": "THE CITY OF KYIV", "85": "THE CITY OF SEVASTOPOL'",
}
OUT_DIR = schema.RAW_DIR / "ukraine" / "ukrstat_census2001"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Ukrstat — All-Ukrainian Population Census 2001: nationality and mother tongue by region

- **Publisher**: State Statistics Committee of Ukraine (Державний комітет статистики України; today the State
  Statistics Service of Ukraine, Ukrstat), census website <{base}/eng/>.
- **Table**: "The distribution of the population by nationality and mother tongue" (box 5.1W), section
  "Nationality and citizenship" — selection page {select}. Query used for every territory:
  `{table}?botton=cens_db&box=5.1W&k_t=<code>&p=<offset>&rz=1_1&rz_b=2_1` (permanent population, total
  population, both sexes; 25 nationalities per page, `p` = row offset).
- **Content**: for each nationality (Ukrainian first, then the other nationalities in the census list, then the
  residual rows as published), persons in total and by mother tongue: the language of their nationality,
  Ukrainian, Russian, other language. Territories: Ukraine (00), the Autonomous Republic of Crimea, the 24
  oblasts, Kyiv city and Sevastopol city council ({n_terr} territories).
- **Reference date**: 5 December 2001 (census day); permanent population.
- **Download date**: {date}
- **Licence**: no reuse licence is stated on the census website (footer "© 2003-2004, State Statistics Committee
  of Ukraine"). Shown citing "State Statistics Committee of Ukraine, All-Ukrainian Population Census 2001"; the raw
  pages are **not versioned** (CLAUDE.md: sources without a clear licence); regenerate them with
  `pipeline/download_ukrstat_ukraine.py`.
- **Files** ({n_files} pages, windows-1251 HTML as served):
{files}
- Transform: `pipeline/transform_ukrstat_ukraine.py`.
"""


def get(session: requests.Session, url: str, params: dict | None = None) -> bytes:
    """GET with retries. The census site redirects to /dberror.html when its database is busy (seen after
    ~80 consecutive queries on 2026-11-23): wait and retry."""
    for attempt in range(6):
        try:
            r = session.get(url, params=params, headers=HEADERS, timeout=120, allow_redirects=False)
            if r.status_code == 302 and "dberror" in r.headers.get("Location", ""):
                raise requests.RequestException("census database busy (/dberror.html)")
            r.raise_for_status()
            return r.content
        except requests.RequestException as e:
            if attempt == 5:
                raise
            wait = 30 * 2 ** attempt
            print(f"  {e}; retrying in {wait} s", flush=True)
            time.sleep(wait)
    raise AssertionError


def n_pages(html: str) -> int:
    m = re.search(r"Page\s*<b>\d*</b>.*?<b>(\d+)</b>", html)  # page number blank after the first page
    if not m:
        raise ValueError("page count not found")
    return int(m.group(1))


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    select = get(s, SELECT_PAGE).decode("cp1251")
    for code in TERRITORIES:
        if f"value={code}" not in select.replace('"', "").replace("value=00 SELECTED", ""):
            raise ValueError(f"territory {code} not offered on {SELECT_PAGE}")
    lines = []
    for code in TERRITORIES:
        offset, pages = 0, None
        while pages is None or offset < pages * PAGE_SIZE:
            params = {"botton": "cens_db", "box": "5.1W", "k_t": code, "p": str(offset), "rz": "1_1", "rz_b": "2_1"}
            path = OUT_DIR / f"nationality_language_{code}_p{offset:03d}.html"
            if path.is_file() and b"Pages:" in path.read_bytes():  # resume an interrupted run
                content = path.read_bytes()
            else:
                content = get(s, TABLE, params)
                time.sleep(2)
            text = content.decode("cp1251")
            if pages is None:
                pages = n_pages(text)
            path.write_bytes(content)
            lines.append(f"  - `{path.name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
            offset += PAGE_SIZE
        print(code, TERRITORIES[code], pages, "pages", flush=True)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(base=BASE, select=SELECT_PAGE, table=TABLE, n_terr=len(TERRITORIES),
                         date=dt.date.today().isoformat(), n_files=len(lines), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
