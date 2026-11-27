r"""Download the total population of Brčko District (BHAS estimate) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` has no Bosnian regions; the two entities are covered by their own offices
(pipeline/download_fzs_fbih_population.py, pipeline/download_rzs_rs_population.py).

For Brčko District, the Agency for Statistics of Bosnia and Herzegovina (BHAS), branch office Brčko, publishes a
yearly bulletin "DEMOGRAFIJA u Brčko distriktu BiH <y-4> - <y>. godina" (PDF, Bosnian), at
https://bhas.gov.ba/data/Publikacije/Bilteni/<publication year>/BRC_07_<data year>_Y4_1_BS.pdf (2026 edition:
data year 2025). The server answers a missing file with a 6-byte HTML page (status 200), so a candidate counts only
if it starts with "%PDF". The script tries the data years from the current year down, newest first.

Read (pdftotext -layout): table "PROCJENA BROJA STANOVNIKA 2005-<y>.GODINA NA OSNOVU REZULTATA POPISA STANOVNIŠTVA,
DOMAĆINSTAVA I STANOVA U BIH 2013.GODINE (bez podataka o vanjskim migracijama)": rows "<year> <total> <male>
<female>" with "." as thousands separator; the newest year row is used. Checks: male + female = total, and the
age table "Procjena na dan 31.12.<year>" of the same bulletin dates the estimate and repeats the total. The bulletin
states that the estimate is based on the 2013 census, vital statistics and internal migration, without external
migration data; the tooltip says "31 Dec <year>".

Geography: Brčko District = NUTS 2024 `BA03`. `BA` (NUTS 0) gets no population (sources are never summed).

Licence: the bulletin only says "Obavezni ste da prilikom dozvoljenih radnji, u svom proizvodu ili aplikaciji
navedete izvor podataka" (cite the source in permitted uses); no open licence stated -> the PDF is NOT versioned
(CLAUDE.md, sources without a clear licence); this script regenerates it. SHA-256 in SOURCE.md.

Requires pdftotext (Poppler; Git for Windows ships it as /mingw64/bin/pdftotext), as
download_sark_census2022_population.py.

Writes:
  data/raw/bih/bhas_brcko_population/BRC_07_<year>_Y4_1_BS.pdf (not versioned) + SOURCE.md
  data/processed/population/bih_bhas_brcko_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_bhas_brcko_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "bih/bhas_brcko_population"
URL = "https://bhas.gov.ba/data/Publikacije/Bilteni/{pub}/BRC_07_{year}_Y4_1_BS.pdf"
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "bih" / "bhas_brcko_population"
OUT = schema.PROCESSED_DIR / "population" / "bih_bhas_brcko_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
REGION_ID, LEVEL, BOUNDARY_VERSION = "BA03", "NUTS2", "NUTS2024"
TABLE_HEAD = re.compile(r"PROCJENA BROJA STANOVNI\S* 2005\s*-\s*(\d{4})\s*\.?\s*GODINA NA OSNOVU REZULTATA POPISA")
NEXT_HEAD = re.compile(r"PROCJENA BROJA DOMA")
ROW = re.compile(r"^\s*(\d{4})\s+(\d{1,3}(?:\.\d{3})+|\d{1,3})\s+(\d{1,3}(?:\.\d{3})+|\d{1,3})"
                 r"\s+(\d{1,3}(?:\.\d{3})+|\d{1,3})\s*$")
DATE_RX = re.compile(r"Procjena na dan\s+31\.12\.(\d{4})")

SOURCE_MD = """# BHAS — population estimate of Brčko District, 31 Dec {year}

- **Publisher**: Agencija za statistiku Bosne i Hercegovine (Agency for Statistics of Bosnia and Herzegovina,
  BHAS), Podružnica/Ekspozitura Brčko (branch office Brčko).
- **Publication**: bulletin "DEMOGRAFIJA u Brčko distriktu BiH {first} - {year}. godina" (yearly, Bosnian).
- **File**: `{name}` — {url} ({size} bytes, SHA-256 {sha}).
- **Reference date**: 31 December {year} (age table "Procjena na dan 31.12.{year}"); table "Procjena broja
  stanovnika 2005-{year}. godina na osnovu rezultata Popisa stanovništva, domaćinstava i stanova u BiH 2013.
  godine (bez podataka o vanjskim migracijama)", newest year row. The bulletin's preface: estimates based on the
  2013 census (30 Sep 2013), vital statistics and internal migration in Brčko District; **without external
  migration data**.
- **Download date**: {date}
- **Licence**: no open licence stated; the bulletin requires citing the source ("Obavezni ste da prilikom
  dozvoljenih radnji, u svom proizvodu ili aplikaciji navedete izvor podataka") → shown citing BHAS; the PDF is
  **not versioned** (regenerate it with the script).
- **Variable**: estimated total population of Brčko District = {total} (male + female sum exactly to it, and the
  age table repeats it; checked). Shown as the total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: NUTS 2024 `BA03` (Brčko District). The Federation of BiH (`BA01`), Republika Srpska (`BA02`) and
  Bosnia and Herzegovina as a whole (`BA`) are not covered by this source.
- **Reproduce**: `pipeline/download_bhas_brcko_population.py` → `data/processed/population/bih_bhas_brcko_population.csv`.
"""


def _int(s: str) -> int:
    return int(s.replace(".", ""))


def pdf_text(pdf: Path) -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-layout", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True)
    return res.stdout.decode("utf-8", errors="replace")


def parse(text: str) -> tuple[int, int, int]:
    """(newest year, total population, first year of the bulletin) from the bulletin text."""
    heads = list(TABLE_HEAD.finditer(text))
    if not heads:
        raise SystemExit("table 'PROCJENA BROJA STANOVNIKA 2005-<year>.GODINA NA OSNOVU REZULTATA POPISA' not found")
    head = heads[-1]  # the first match is the table of contents
    body = text[head.end():]
    stop = NEXT_HEAD.search(body)
    body = body[:stop.start()] if stop else body
    rows = {}
    for line in body.splitlines():
        m = ROW.match(line)
        if m:
            rows[int(m.group(1))] = tuple(_int(g) for g in m.group(2, 3, 4))
    if not rows:
        raise SystemExit("no '<year> <total> <male> <female>' rows under the estimate table")
    year = max(rows)
    if year != int(head.group(1)):
        raise SystemExit(f"newest row {year} != table title year {head.group(1)}")
    total, male, female = rows[year]
    if male + female != total:
        raise SystemExit(f"{year}: male {male} + female {female} != total {total}")
    if year not in {int(y) for y in DATE_RX.findall(text)}:
        raise SystemExit(f"age table 'Procjena na dan 31.12.{year}' not found")
    if not re.search(rf"\b{total // 1000}\.{total % 1000:03d}\b", text[text.find(f"31.12.{year}"):]):
        raise SystemExit(f"age table does not repeat the total {total}")
    first = re.search(r"(\d{4})\s*-\s*(\d{4})\s*\.\s*godina", text)
    return year, total, int(first.group(1)) if first else year - 4


def frame(year: int, total: int) -> pd.DataFrame:
    return pd.DataFrame([{"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                          "year": year, "population": total, "source_id": SOURCE_ID}])[POP_COLUMNS]


def candidates(today: dt.date) -> list[tuple[int, str]]:
    """(data year, URL) to try, newest first: bulletin of year Y published in Y+1 (or late in Y)."""
    out = []
    for year in range(today.year, today.year - 4, -1):
        for pub in (year + 1, year):
            out.append((year, URL.format(pub=pub, year=year)))
    return out


def fetch_pdf(url: str) -> bytes | None:
    r = requests.get(url, headers=HEADERS, timeout=120)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.content if r.content.startswith(b"%PDF") else None


def download() -> Path:
    for year, url in candidates(dt.date.today()):
        content = fetch_pdf(url)
        if content is None:
            continue
        RAW.mkdir(parents=True, exist_ok=True)
        for old in RAW.glob("BRC_07_*_Y4_1_BS.pdf"):
            old.unlink()
        path = RAW / url.rsplit("/", 1)[1]
        path.write_bytes(content)
        got, total, first = parse(pdf_text(path))
        if got != year:
            raise SystemExit(f"{path.name}: newest estimate year {got}, file name says {year}")
        (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
            year=year, first=first, name=path.name, url=url, size=len(content),
            sha=hashlib.sha256(content).hexdigest(), date=dt.date.today().isoformat(), total=total),
            encoding="utf-8")
        return path
    raise SystemExit("no BRC_07_<year>_Y4_1_BS.pdf bulletin found on bhas.gov.ba")


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        files = sorted(RAW.glob("BRC_07_*_Y4_1_BS.pdf"))
        if not files:
            print(f"Missing {RAW}/BRC_07_<year>_Y4_1_BS.pdf; run without --offline")
            return 1
        path = files[-1]
    else:
        path = download()
    year, total, _ = parse(pdf_text(path))
    df = frame(year, total)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: Brcko District, 31 Dec {year}, {total} residents")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
