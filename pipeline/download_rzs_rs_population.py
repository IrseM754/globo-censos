r"""Download the total population of Republika Srpska (RZS RS mid-year estimate) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` has no Bosnian regions, and the state agency (BHAS) publishes no post-census estimates.

The Republika Srpska Institute of Statistics (Републички завод за статистику Републике Српске, RZS RS) publishes a
yearly release "Процјене становништва / Population estimates" (2026 edition: no. 185/26 of 1 June 2026, mid-year
estimates 2013–2025) with an attached workbook. Both sit in a folder per edition under
https://www.rzs.rs.ba/static/uploads/saopstenja/stanovnistvo/procene_stanovnistva/ ("2013-2024/", "2013-2025/", …),
which the server lists; the newest "2013-<year>/" folder and its "Procjene_Stanovnistva_2013_<year>.xlsx" are used.

Read: sheet "Tabela_1" (population estimates by sex, mid-year, Republika Srpska): the newest year column of the
row "УКУПНО … TOTAL". Check: the male and female rows sum exactly to it. The mid-year estimate is, as the release
says, the average estimated population of the year.

Geography: Republika Srpska = NUTS 2024 `BA02` (as in the 2013 census data of the map). The Federation of BiH
(`BA01`, pipeline/download_fzs_fbih_population.py) and Brčko District (`BA03`) are other offices; `BA` (NUTS 0) gets
no population (sources are never summed). The cities and municipalities of the workbook have no geometry in the
map yet and are not written.

Licence: the release says "These data can be used provided the source is acknowledged" → the workbook is versioned.

Writes:
  data/raw/bih/rzs_rs_population/Procjene_Stanovnistva_2013_<year>.xlsx + SOURCE.md
  data/processed/population/bih_rzs_rs_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_rzs_rs_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import openpyxl
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "bih/rzs_rs_population"
FOLDER = "https://www.rzs.rs.ba/static/uploads/saopstenja/stanovnistvo/procene_stanovnistva/"
EDITION_RX = re.compile(r'href="(2013-(\d{4}))/"')
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "bih" / "rzs_rs_population"
OUT = schema.PROCESSED_DIR / "population" / "bih_rzs_rs_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
REGION_ID, LEVEL, BOUNDARY_VERSION = "BA02", "NUTS2", "NUTS2024"
SHEET = "Tabela_1"
TITLE_KEY = "POPULATION ESTIMATES, BY SEX - MID-YEAR"
ROWS = ("TOTAL", "Male", "Female")

SOURCE_MD = """# RZS RS — mid-year population estimate of Republika Srpska, {year}

- **Publisher**: Републички завод за статистику Републике Српске (Republika Srpska Institute of Statistics),
  Banja Luka; department for population statistics.
- **Release**: "Процјене становништва / Population estimates" (annual release, population statistics), edition
  folder {folder} (release PDF and workbook; the server lists the editions).
- **File**: `{name}` — {url} ({size} bytes, SHA-256 {sha}).
- **Reference date**: mid-year {year} (the average estimated population of {year}, as the release defines the
  mid-year estimate); sheet "{sheet}", newest year column. Estimates based on the 2013 census plus births, deaths
  and internal migration.
- **Download date**: {date}
- **Licence**: the release states "These data can be used provided the source is acknowledged" → versioned.
- **Variable**: estimated total population of Republika Srpska = {total} (row "УКУПНО / TOTAL"; male + female sum
  exactly to it, checked). Shown as the total population in the tooltip and panel (Phase 0c F2, QUESTIONS.md
  Q58.3), never mixed with the shares of the map modes.
- **Geography**: NUTS 2024 `BA02` (Republika Srpska). The Federation of BiH (`BA01`), Brčko District (`BA03`) and
  Bosnia and Herzegovina as a whole (`BA`) are not covered by this source.
- **Reproduce**: `pipeline/download_rzs_rs_population.py` → `data/processed/population/bih_rzs_rs_population.csv`.
"""


def get(url: str) -> requests.Response:
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    return r


def newest_edition(listing: str) -> tuple[str, int]:
    """(folder name, last estimate year) of the newest "2013-<year>/" edition folder."""
    found = {int(m.group(2)): m.group(1) for m in EDITION_RX.finditer(listing)}
    if not found:
        raise SystemExit(f"no 2013-<year>/ edition folder listed at {FOLDER}")
    year = max(found)
    return found[year], year


def table1(rows: list[tuple]) -> tuple[int, int]:
    """(newest year, total population) from sheet Tabela_1."""
    if not any(isinstance(c, str) and TITLE_KEY in c for r in rows[:8] for c in r):
        raise SystemExit(f"{SHEET}: title with {TITLE_KEY!r} not found")
    header = next((r for r in rows if sum(isinstance(c, int) and 2000 < c < 2100 for c in r) >= 5), None)
    if header is None:
        raise SystemExit(f"{SHEET}: year header not found")
    years = {c: j for j, c in enumerate(header) if isinstance(c, int) and 2000 < c < 2100}
    year = max(years)
    col = years[year]
    values = {}
    for r in rows:
        tag = next((c.strip() for c in reversed(r) if isinstance(c, str) and c.strip()), None) if r else None
        if tag in ROWS:
            v = r[col]
            if not isinstance(v, (int, float)) or v <= 0 or v != int(v):
                raise SystemExit(f"{SHEET} {tag} {year}: {v!r}")
            values[tag] = int(v)
    if set(values) != set(ROWS):
        raise SystemExit(f"{SHEET}: rows found {sorted(values)}, expected {ROWS}")
    if values["Male"] + values["Female"] != values["TOTAL"]:
        raise SystemExit(f"{SHEET} {year}: male + female != total ({values})")
    return year, values["TOTAL"]


def read(path: Path) -> tuple[int, int]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    return table1(list(wb[SHEET].iter_rows(values_only=True)))


def frame(year: int, total: int) -> pd.DataFrame:
    return pd.DataFrame([{"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                          "year": year, "population": total, "source_id": SOURCE_ID}])[POP_COLUMNS]


def download() -> Path:
    edition, last = newest_edition(get(FOLDER).text)
    folder = urljoin(FOLDER, edition + "/")
    name = f"Procjene_Stanovnistva_2013_{last}.xlsx"
    if f'href="{name}"' not in get(folder).text:
        raise SystemExit(f"{name} not listed in {folder}")
    url = urljoin(folder, name)
    content = get(url).content
    if not content.startswith(b"PK"):
        raise SystemExit(f"{url} is not an xlsx file")
    RAW.mkdir(parents=True, exist_ok=True)
    for old in RAW.glob("Procjene_Stanovnistva_2013_*.xlsx"):
        old.unlink()
    path = RAW / name
    path.write_bytes(content)
    year, total = read(path)
    if year != last:
        raise SystemExit(f"{name}: newest year column {year}, folder says {last}")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, folder=folder, name=name, url=url, size=len(content), sha=hashlib.sha256(content).hexdigest(),
        sheet=SHEET, date=dt.date.today().isoformat(), total=total), encoding="utf-8")
    return path


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        files = sorted(RAW.glob("Procjene_Stanovnistva_2013_*.xlsx"))
        if not files:
            print(f"Missing {RAW}/Procjene_Stanovnistva_2013_<year>.xlsx; run without --offline")
            return 1
        path = files[-1]
    else:
        path = download()
    year, total = read(path)
    df = frame(year, total)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: Republika Srpska, mid-{year}, {total} residents")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
