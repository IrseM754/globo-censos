r"""Download ISTAT "Popolazione residente per età e sesso al 1° gennaio" (POSAS, demo.istat.it), Italy.

Phase 0c, F2 (QUESTIONS.md Q58.3): total population of each region from the most recent official population
statistic. Eurostat `demo_r_pjanaggr3` gives Italy's NUTS regions at 1 January 2025 and the municipalities (LAU)
had no population. ISTAT's app "POS" on demo.istat.it publishes the resident population at 1 January by sex and
single year of age for every municipality, province and region; the newest year is detected from the page
(on 2026-11-28: 1 January 2026, an estimate consistent with the census results and the provisional 2025
demographic balance; files dated 30 Mar 2026).

Each CSV (";"-separated, UTF-8 with BOM) has a title line, a header ("Codice comune|provincia|regione";
name; "Età"; "Totale maschi"; "Totale femmine"; "Totale"), one row per territory x age 0..100 plus the row
Età = 999 (= all ages), and a closing note line.

Writes:
  data/raw/italia/istat_posas/POSAS_<year>_it_Comuni.zip
  data/raw/italia/istat_posas/POSAS_<year>_it_Province.zip
  data/raw/italia/istat_posas/POSAS_<year>_it_Regioni.zip   (+ SOURCE.md)
  data/raw/italia/istat_posas/former_units/POSAS_<y>_it_Comuni.zip   municipalities at 1 January of the newest year of
      the foreign-residents timeline (istat_rcs_timeline): population of the LAU 2024 units merged since, whose
      newest figures on the map are from that year (they have no row in the newest POSAS file)

Usage:
  .venv\Scripts\python.exe pipeline/download_istat_posas.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import re
import sys
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://demo.istat.it/app/?i=POS&l=it"
DATA = "https://demo.istat.it/data/posas/"
RAW = schema.RAW_DIR / "italia" / "istat_posas"
UA = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}
KINDS = {"Comuni": "Codice comune", "Province": "Codice provincia", "Regioni": "Codice regione"}
FORMER = RAW / "former_units"
TIMELINE = schema.RAW_DIR / "italia" / "istat_rcs_timeline"


def fetch(name: str, year: int, code_col: str) -> tuple[bytes, str]:
    """Download one POSAS zip and check it holds one CSV of that reference date with the expected code column."""
    r = requests.get(DATA + name, timeout=600, headers=UA)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        members = z.namelist()
        head = z.read(members[0])[:400].decode("utf-8-sig", "replace")
    if len(members) != 1 or f"1° gennaio {year}" not in head or f'"{code_col}"' not in head:
        raise RuntimeError(f"{name}: unexpected content {members} / {head[:120]!r}")
    sha = hashlib.sha256(r.content).hexdigest()
    print(f"{name}: {len(r.content)} bytes")
    return r.content, f"  - `{name}` ({len(r.content)} bytes, SHA-256 {sha}; contains `{members[0]}`)"

SOURCE_MD = """# ISTAT — Popolazione residente per età e sesso al 1° gennaio (demo.istat.it, POSAS)

- **Page**: {page} («Popolazione residente per sesso, età e stato civile al 1° gennaio», tab «Area download»).
  Files: `{data}POSAS_<year>_it_<Comuni|Province|Regioni>.zip`.
- **Download date**: {downloaded}
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes
  (https://www.istat.it/note-legali/); source: Istat, demo.istat.it.
- **Reference date**: 1 January {year}. Resident population; the page states that the population by age and
  sex at 1 January {year} is an estimate consistent with the census results and the provisional demographic
  balance of {prev_year}, and that its territorial distribution follows that balance.
- **Content**: one row per territory × single year of age (0–100) and the row Età = 999 (all ages), with
  Totale maschi, Totale femmine, Totale. Territories: municipalities (6-digit ISTAT code, the LAU code),
  provinces (3 digits) and regions (2 digits). Used only for the total population (F2 field).
- **Files**:
{files}
- **Former municipalities**: `former_units/` holds the municipal file at 1 January {older_year} (newest year of the
  foreign-residents timeline, `../istat_rcs_timeline/`), used only for the LAU 2024 municipalities merged since,
  whose newest figures on the map are from that year:
{older_files}
- **Reproduce**: `pipeline/download_istat_posas.py`; then `pipeline/population_istat_italy.py`.
"""


def main() -> int:
    page = requests.get(PAGE, timeout=120, headers=UA)
    page.raise_for_status()
    years = sorted({int(y) for y in re.findall(r"POSAS_(\d{4})_it_Comuni\.zip", page.text)})
    if not years:
        raise RuntimeError("no POSAS download links found on the page")
    year = years[-1]
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for kind, code_col in KINDS.items():
        name = f"POSAS_{year}_it_{kind}.zip"
        content, line = fetch(name, year, code_col)
        (RAW / name).write_bytes(content)
        lines.append(line)
    older_year = max(int(d.name) for d in TIMELINE.iterdir() if d.is_dir() and d.name.isdigit())
    FORMER.mkdir(exist_ok=True)
    name = f"POSAS_{older_year}_it_Comuni.zip"
    content, older_line = fetch(name, older_year, KINDS["Comuni"])
    (FORMER / name).write_bytes(content)
    for old in FORMER.glob("POSAS_*_it_Comuni.zip"):
        if old.name != name:
            old.unlink()
    for old in RAW.glob("POSAS_*_it_*.zip"):  # keep only the newest year
        if not old.name.startswith(f"POSAS_{year}_"):
            old.unlink()
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        page=PAGE, data=DATA, downloaded=dt.date.today().isoformat(), year=year, prev_year=year - 1,
        files="\n".join(lines), older_year=older_year, older_files=older_line), encoding="utf-8")
    print(f"wrote {RAW / 'SOURCE.md'} (reference year {year})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
