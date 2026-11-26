r"""Download ISTAT "Popolazione residente per cittadinanza o paese di nascita" (RCS, demo.istat.it), Italy.

Phase 0c (QUESTIONS.md Q58): Italy is still drawn with the Eurostat 2021 census hub. ISTAT publishes on
demo.istat.it the WHOLE resident population (Italians included, not only foreigners) on 1 January by sex,
municipality and single citizenship, and by sex, municipality and single country of birth (app "RCS",
series since 2002). The newest year with a breakdown by country is detected from the RCS page (on
2026-11-26: 1 January 2025, files dated 15 Dec 2025; for 1 January 2026 demo.istat.it so far only publishes
foreign residents by sex and age, without citizenship).

Each CSV (";"-separated, UTF-8) has one row per territory x country with columns Anno, Codice Istat,
Denominazione, Codice stato di cittadinanza|nascita, Stato di ..., Zona, Continente, Maschi, Femmine,
Totale. Territories: 7 895 municipalities (6-digit ISTAT code = LAU code), 107 provinces (3 digits),
regions (2 digits), 5 macro-areas (1 digit) and Italy.

Writes:
  data/raw/italia/istat_rcs/Dati_RCS_cittadinanza_<year>.zip
  data/raw/italia/istat_rcs/Dati_RCS_nascita_<year>.zip  (+ SOURCE.md)

The transform into the common long format is a separate step (PROGRESS.md, Phase 0c, Italy).

Usage:
  .venv\Scripts\python.exe pipeline/download_istat_rcs.py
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

PAGE = "https://demo.istat.it/app/?i=RCS&l=it"
DATA = "https://demo.istat.it/data/rcs/"
RAW = schema.RAW_DIR / "italia" / "istat_rcs"
UA = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# ISTAT — Popolazione residente per cittadinanza o paese di nascita (demo.istat.it, RCS)

- **Page**: {page} («Popolazione residente al 1° gennaio per sesso, comune e singola cittadinanza o paese
  di nascita dal 2002», tab «Area download»). Files: `{data}Dati_RCS_<cittadinanza|nascita>_<year>.zip`.
- **Download date**: {downloaded}
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes
  (https://www.istat.it/note-legali/); source: Istat, demo.istat.it.
- **Reference date**: 1 January {year}. Whole resident population (Italian citizens included), from the
  municipal population registers made consistent with the permanent population census. Newest year with a
  breakdown by country on the download date (for 1 January {next_year} only foreign residents by sex and age
  are published so far).
- **Content**: one row per territory × country of citizenship (or of birth): Anno, Codice Istat,
  Denominazione, Codice stato, Stato, Zona, Continente, Maschi, Femmine, Totale. Territories: municipalities
  (6-digit ISTAT code), provinces (3 digits), regions (2 digits), macro-areas (1 digit) and Italy.
  Citizenship includes «Apolide» (stateless).
- **Files**:
{files}
- **Reproduce**: `pipeline/download_istat_rcs.py`.
"""


def main() -> int:
    page = requests.get(PAGE, timeout=120, headers=UA)
    page.raise_for_status()
    years = {kind: sorted(int(y) for y in re.findall(rf"Dati_RCS_{kind}_(\d{{4}})\.zip", page.text))
             for kind in ("cittadinanza", "nascita")}
    if not years["cittadinanza"] or not years["nascita"]:
        raise RuntimeError("no RCS download links found on the page")
    year = min(years["cittadinanza"][-1], years["nascita"][-1])
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for kind in ("cittadinanza", "nascita"):
        name = f"Dati_RCS_{kind}_{year}.zip"
        r = requests.get(DATA + name, timeout=600, headers=UA)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:  # sanity check: one CSV with the expected header
            members = z.namelist()
            header = z.read(members[0])[:200].decode("utf-8", "replace")
        if len(members) != 1 or not header.startswith("Anno;Codice Istat;"):
            raise RuntimeError(f"{name}: unexpected content {members} / {header[:60]!r}")
        (RAW / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{name}` ({len(r.content)} bytes, SHA-256 {sha}; contains `{members[0]}`)")
        print(f"{name}: {len(r.content)} bytes")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        page=PAGE, data=DATA, downloaded=dt.date.today().isoformat(), year=year, next_year=year + 1,
        files="\n".join(lines)), encoding="utf-8")
    print(f"wrote {RAW / 'SOURCE.md'} (reference year {year})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
