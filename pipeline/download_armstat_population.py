r"""Download the newest quarterly permanent population of Armenia by marz and Yerevan (Armstat) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Armenia is
outside NUTS; Armstat publishes the permanent population every quarter ("Number of Permanent Population of RA as of
1 January / April / July / October in <year>", current statistics on the base of the 2022 census) by marz, Yerevan
and town, in thousands with one decimal (i.e. rounded to 100 persons).

Where: the publication list https://armstat.am/en/?nid=82 links each release (./?nid=82&id=<n>); the script takes
the newest quarter listed there, opens its page and downloads the spreadsheet archive population_DD_MM_YY.7z (one
xlsx, Armenian and English labels side by side; the "_word" archive and the PDF hold the same table).

Geography: the rows "c.Yerevan" and the 10 marzes (English label of column E; the town rows under "including:" are
not units of the map) -> AMADM2023 P-codes (level marz), matched by English name (NAME_FIXES for "Gegharqunik").
The figure written is the published one times 1000 (persons, rounded to hundreds as published; the panel cites the
source). Check: the 11 units add up to "The Republic of Armenia" within the rounding of the published figures.

Licence: the Armstat website states "By using the website, please refer to Statistical Committee RA. All rights
reserved." -> no open licence: the figures are shown citing Armstat and the raw archive is NOT versioned (CLAUDE.md,
sources without a clear licence, as download_armstat_armenia.py); this script regenerates it. SHA-256 in SOURCE.md.

Requires 7-Zip (C:\Program Files\7-Zip\7z.exe or `7z` on PATH), as download_armstat_armenia.py.

Writes:
  data/raw/armenia/armstat_population/population_DD_MM_YY.7z (not versioned) + SOURCE.md
  data/processed/population/armenia_armstat_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_armstat_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_armstat_armenia import seven_zip  # noqa: E402

SOURCE_ID = "armenia/armstat_population"
BASE = "https://armstat.am"
LIST_URL = f"{BASE}/en/?nid=82"
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "armenia" / "armstat_population"
OUT = schema.PROCESSED_DIR / "population" / "armenia_armstat_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
MONTHS = {"January": 1, "April": 4, "July": 7, "October": 10}
RELEASE_RE = re.compile(r'href="\./\?nid=82&(?:amp;)?id=(\d+)">([^<]*Permanent Population[^<]*?as of\s+1\s+'
                        r'(January|April|July|October)\s+in\s+(\d{4}))\s*</a>', re.I)
ARCHIVE_RE = re.compile(r"file/article/(population_\d\d_\d\d_\d\d)\.7z")
DATE_RE = re.compile(r"as of\s+(January|April|July|October)\s+1,\s*(\d{4})", re.I)
TOTAL_LABEL = "The Republic of Armenia"
NAME_FIXES = {"c.Yerevan": "Yerevan", "Gegharqunik": "Gegharkunik"}

SOURCE_MD = """# Armstat — permanent population of the Republic of Armenia by marz, as of {date}

- **Publisher**: Statistical Committee of the Republic of Armenia (Armstat).
- **Source page**: {page} ("{title}"; publication list {list_url}).
- **File URL**: {url} (xlsx inside a 7z archive; the PDF and the "_word" archive hold the same table).
- **Reference date**: {date}. Permanent population, current statistics on the base of the 2022 population census.
- **Download date**: {today}
- **Licence**: no open licence. The website states "By using the website, please refer to Statistical Committee RA.
  All rights reserved." The figures are shown citing Armstat; the raw archive is not versioned (CLAUDE.md: sources
  without a clear licence), regenerate it with `pipeline/download_armstat_population.py`.
- **Variable**: total permanent population, published in thousands with one decimal (rounded to 100 persons); written
  as persons (× 1000). Shown as the region's total population in the tooltip and panel (Phase 0c F2,
  QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: Yerevan and the 10 marzes -> AMADM2023 (town rows not used). Checked: the 11 units add up to the
  national figure within the rounding of the published figures.
- **File**: `{file}` ({size} bytes, SHA-256 {sha}).
- **Reproduce**: `pipeline/download_armstat_population.py` → `data/processed/population/armenia_armstat_population.csv`.
"""


def get(url: str) -> requests.Response:
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    return r


def newest_release(listing: str) -> tuple[str, str]:
    """(release page URL, title) of the newest quarter in the publication list."""
    found = [(int(y), MONTHS[m.capitalize()], rid, " ".join(html.unescape(t).split()))
             for rid, t, m, y in RELEASE_RE.findall(listing)]
    if not found:
        raise SystemExit(f"no 'Permanent Population ... as of 1 <month> in <year>' release in {LIST_URL}")
    _, _, rid, title = max(found)
    return f"{BASE}/en/?nid=82&id={rid}", title


def download() -> Path:
    page, title = newest_release(get(LIST_URL).text)
    archives = sorted(set(ARCHIVE_RE.findall(get(page).text)))
    if len(archives) != 1:
        raise SystemExit(f"{page}: expected one population_DD_MM_YY.7z, found {archives}")
    url = f"{BASE}/file/article/{archives[0]}.7z"
    content = get(url).content
    if not content.startswith(b"7z\xbc\xaf\x27\x1c"):
        raise SystemExit(f"{url}: not a 7z archive")
    RAW.mkdir(parents=True, exist_ok=True)
    for old in RAW.glob("*.7z"):
        old.unlink()
    path = RAW / f"{archives[0]}.7z"
    path.write_bytes(content)
    month, year, _ = read(path)
    date = f"1 {next(k for k, v in MONTHS.items() if v == month)} {year}"
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        date=date, page=page, title=title, list_url=LIST_URL, url=url, today=dt.date.today().isoformat(),
        file=path.name, size=len(content), sha=hashlib.sha256(content).hexdigest()), encoding="utf-8")
    return path


def read(path: Path) -> tuple[int, int, list[tuple[str, object]]]:
    """(month, year, [(English label, total)]) of the xlsx inside the archive."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([seven_zip(), "e", "-y", f"-o{tmp}", str(path), "*.xlsx"], check=True, capture_output=True)
        books = list(Path(tmp).glob("*.xlsx"))
        if len(books) != 1:
            raise SystemExit(f"{path.name}: expected one xlsx, found {[b.name for b in books]}")
        content = books[0].read_bytes()   # read into memory: a read-only workbook keeps the file open on Windows
    rows = list(openpyxl.load_workbook(io.BytesIO(content), data_only=True).worksheets[0].iter_rows(values_only=True))
    month = year = None
    for r in rows[:10]:
        m = DATE_RE.search(str(r[0] or ""))
        if m:
            month, year = MONTHS[m.group(1).capitalize()], int(m.group(2))
    if year is None:
        raise SystemExit(f"{path.name}: no 'as of <month> 1, <year>' line")
    data = [(" ".join(str(r[4]).split()), r[1]) for r in rows if len(r) > 4 and r[4] is not None]
    return month, year, data


def parse(year: int, data: list[tuple[str, object]], units: dict[str, str]) -> pd.DataFrame:
    total, rows = None, []
    for label, v in data:
        if label == TOTAL_LABEL:
            total = v
            continue
        name = NAME_FIXES.get(label, label)
        if name in units:
            if not isinstance(v, (int, float)):
                raise SystemExit(f"{label}: unexpected value {v!r}")
            rows.append({"region_id": units[name], "level": "marz", "boundary_version": "AMADM2023",
                         "population": round(v * 1000)})
    got = [r["region_id"] for r in rows]
    if sorted(got) != sorted(units.values()):
        raise SystemExit(f"units do not match AMADM2023: got {sorted(got)}")
    if not isinstance(total, (int, float)):
        raise SystemExit("no national figure in the table")
    # each published figure is rounded to 0.1 thousand: the sum may differ by up to 0.05 per unit
    if abs(sum(r["population"] for r in rows) - total * 1000) > 50 * (len(rows) + 1):
        raise SystemExit(f"units add up to {sum(r['population'] for r in rows)}, national {total * 1000:.0f}")
    # Armenia as a whole (AMADM2024, the "Countries" level): the published national figure, not the sum of the marzes
    rows.append({"region_id": "AM", "level": "NUTS0", "boundary_version": "AMADM2024", "population": round(total * 1000)})
    df = pd.DataFrame(rows)
    df["year"] = year
    df["source_id"] = SOURCE_ID
    return df[POP_COLUMNS]


def catalog() -> dict[str, str]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "AMADM2023.regions.csv", dtype=str)
    return dict(zip(cat["name_en"], cat["region_id"]))


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        files = sorted(RAW.glob("*.7z"))
        if not files:
            print(f"Missing archive in {RAW}; run without --offline")
            return 1
        path = files[-1]
    else:
        path = download()
    month, year, data = read(path)
    df = parse(year, data, catalog())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} units, 1/{month}/{year}, total {df.loc[df['level'] != 'NUTS0', 'population'].sum()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
