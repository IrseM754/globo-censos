"""Download the All-Ukrainian Population Census 2001 tables "distribution of the population by nationality and
mother tongue", "distribution of the population by place of birth" and "distribution of the population by
citizenship and age" for Ukraine, the Autonomous Republic of
Crimea, the 24 oblasts, Kyiv city and Sevastopol.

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

Place of birth: section "Migration" -> "The distribution of the population by place of birth" (table 6.1W),
same territories, paged (22 rows per page in the English edition): persons born in the Autonomous Republic of
Crimea, each oblast, Kyiv and Sevastopol, "other countries" (with the CIS countries listed under it) and a last
row whose label the English edition leaves blank; the Ukrainian edition (20 rows per page) labels it «не вказали
місце народження» (place of birth not stated), so its pages for Ukraine (00) are saved too.

Citizenship: section "Nationality and citizenship" -> "The distribution of the population by citizenship and age"
(table 5.3W), same territories, total population (`rz=1_1`), both sexes (`rz_b=2_1`), one page per territory:
total population, citizens of Ukraine, citizens of other countries, of which citizens of the CIS states (each CIS
country listed), and persons without citizenship, by age group (only the "Total" column is used). The English
edition is used: the Ukrainian edition leaves out some rows (e.g. Kyrgyzstan, Tajikistan, Turkmenistan in Kyiv).

Saves every page as served (windows-1251 HTML) to data/raw/ukraine/ukrstat_census2001/
  nationality_language_<k_t>_p<offset>.html
  birthplace_<k_t>_p<offset>.html, birthplace_uk_00_p<offset>.html
  citizenship_<k_t>_p<offset>.html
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
BIRTHPLACE_SELECT = BASE + "/eng/results/migration/m1/"
BIRTHPLACE_TABLE = BASE + "/eng/results/migration/m1/m_61/"
BIRTHPLACE_TABLE_UK = BASE + "/results/migration/migration_1/select_61/"
BIRTHPLACE_PAGE_SIZE = {"en": 22, "uk": 20}
CITIZENSHIP_SELECT = BASE + "/eng/results/nationality_population/nationality_3/"
CITIZENSHIP_TABLE = BASE + "/eng/results/nationality_population/nationality_3/s53/"
CITIZENSHIP_PAGE_SIZE = 25  # one page per territory (16 rows)
# "Page <b>1</b>&nbsp;&nbsp;of&nbsp;&nbsp;<b>2</b>" (English) / "... <b>1</b>&nbsp;&nbsp;із&nbsp;&nbsp;<b>2</b>" (Ukrainian);
# the English table 5.3W writes the Russian «из».
PAGE_COUNT_RE = r"<b>\d*</b>(?:&nbsp;|\s)*(?:of|із|из)(?:&nbsp;|\s)*<b>(\d+)</b>"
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

SOURCE_MD = """# Ukrstat — All-Ukrainian Population Census 2001: nationality and mother tongue, place of birth and citizenship, by region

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
- **Table 2**: "The distribution of the population by place of birth" (box 6.1W), section "Migration" — selection
  page {bp_select}. Query: `{bp_table}?botton=cens_db&box=6.1W&k_t=<code>&p=<offset>` (permanent population;
  22 rows per page). Rows: total population, born in the Autonomous Republic of Crimea, each oblast, Kyiv city and
  Sevastopol city council, "other countries" with the CIS countries listed under it, and a last row whose label
  the English edition leaves blank. The Ukrainian edition (`{bp_table_uk}?botton=cens_db&box=6.1W&k_t=00&p=<offset>`,
  20 rows per page) labels that row «не вказали місце народження» (place of birth not stated); its pages for
  Ukraine (00) are saved to read that label.
- **Table 3**: "The distribution of the population by citizenship and age" (box 5.3W), section "Nationality and
  citizenship" — selection page {ct_select}. Query: `{ct_table}?botton=cens_db&box=5.3W&k_t=<code>&p=0&rz=1_1&rz_b=2_1`
  (permanent population, total population, both sexes; one page per territory). Rows: total population, citizens of
  Ukraine, citizens of other countries, of which citizens of the CIS states (Azerbaijan, Belarus, Armenia, Georgia,
  Kazakhstan, Kyrgyzstan, Moldova, Russian Federation, Tajikistan, Turkmenistan, Uzbekistan), persons without
  citizenship; columns: total and nine age groups (only the total is used). The published rows do not add up to the
  total population: the difference (persons whose citizenship was not recorded) has no row of its own.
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


def save_pages(s: requests.Session, url: str, prefix: str, code: str, page_size: int, extra: dict,
               page_re: str, lines: list[str]) -> int:
    """Save every page of one territory's table (resuming saved pages); returns the number of pages."""
    offset, pages = 0, None
    while pages is None or offset < pages * page_size:
        params = {"botton": "cens_db", "k_t": code, "p": str(offset), **extra}
        path = OUT_DIR / f"{prefix}_{code}_p{offset:03d}.html"
        if path.is_file() and b"</table>" in path.read_bytes() and re.search(page_re, path.read_bytes().decode("cp1251")):
            content = path.read_bytes()
        else:
            content = get(s, url, params)
            time.sleep(2)
        text = content.decode("cp1251")
        if pages is None:
            m = re.search(page_re, text)
            if not m:
                raise ValueError(f"{path.name}: page count not found")
            pages = int(m.group(1))
        path.write_bytes(content)
        lines.append(f"  - `{path.name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        offset += page_size
    return pages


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
    bp_select = get(s, BIRTHPLACE_SELECT).decode("cp1251")
    if 'value="6.1W"' not in bp_select:
        raise ValueError(f"table 6.1W not offered on {BIRTHPLACE_SELECT}")
    for code in TERRITORIES:
        pages = save_pages(s, BIRTHPLACE_TABLE, "birthplace", code, BIRTHPLACE_PAGE_SIZE["en"],
                           {"box": "6.1W"}, PAGE_COUNT_RE, lines)
        print(code, TERRITORIES[code], "place of birth:", pages, "pages", flush=True)
    pages = save_pages(s, BIRTHPLACE_TABLE_UK, "birthplace_uk", "00", BIRTHPLACE_PAGE_SIZE["uk"],
                       {"box": "6.1W", "rz": "", "rz_b": " "},
                       PAGE_COUNT_RE, lines)
    print("00 place of birth (Ukrainian edition):", pages, "pages", flush=True)
    ct_select = get(s, CITIZENSHIP_SELECT).decode("cp1251")
    if 'value="5.3W"' not in ct_select:
        raise ValueError(f"table 5.3W not offered on {CITIZENSHIP_SELECT}")
    for code in TERRITORIES:
        pages = save_pages(s, CITIZENSHIP_TABLE, "citizenship", code, CITIZENSHIP_PAGE_SIZE,
                           {"box": "5.3W", "rz": "1_1", "rz_b": "2_1"}, PAGE_COUNT_RE, lines)
        print(code, TERRITORIES[code], "citizenship:", pages, "pages", flush=True)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(base=BASE, select=SELECT_PAGE, table=TABLE, n_terr=len(TERRITORIES),
                         bp_select=BIRTHPLACE_SELECT, bp_table=BIRTHPLACE_TABLE, bp_table_uk=BIRTHPLACE_TABLE_UK,
                         ct_select=CITIZENSHIP_SELECT, ct_table=CITIZENSHIP_TABLE,
                         date=dt.date.today().isoformat(), n_files=len(lines), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
