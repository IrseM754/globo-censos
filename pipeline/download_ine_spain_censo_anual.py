"""Download Spain's annual Population Census (INE, Censo de Población anual) by municipality, newest year.

Newest official figures for Spain's municipalities (QUESTIONS.md Q58): the yearly census built from the municipal
registers and other administrative sources publishes, for every municipality (LAU), the population by nationality
and by country of birth with INE's "main countries" list (about 60 categories). The provinces and communities keep
the ECP tables (download_ine_spain_ecp.py); this source is used at the municipal level only.

Tables (INE ids, operation 463 "Censo de Población", group NAC-MUN-PROV):
  66323  population by sex and country of nationality (main nationalities): Spain, provinces, municipalities
  66322  population by sex and country of birth (main countries): Spain, provinces, municipalities

The full CSV of each table (all years since 2021, three sexes; several hundred MB) is streamed from
https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/<id>.csv and only the lines of the newest year and sex "Total" are
kept, byte for byte as served (UTF-8 with BOM although the server declares ISO-8859-15; ';' separated, header
line first), gzipped:
  data/raw/espana/ine_censo_anual/<id>_total_<year>.csv.gz        (git-ignored; regenerate with this script)
The category labels of INE's Spanish and English editions (same value ids) come from the Tempus3 API:
  data/raw/espana/ine_censo_anual/<id>_categories_<es|en>.json
+ SOURCE.md with the SHA-256 of every file.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_spain_censo_anual.py
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "espana" / "ine_censo_anual"
CSV_URL = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{t}.csv"
API = "https://servicios.ine.es/wstempus/js/{lang}"
ENCODING = "utf-8-sig"   # the server declares ISO-8859-15, but the bytes are UTF-8 with a BOM
# table -> (description, Tempus3 group id of the category variable)
TABLES = {
    66323: ("population by sex and country of nationality (main nationalities), municipalities", 138559),
    66322: ("population by sex and country of birth (main countries), municipalities", 138555),
}
HEADER = ["Total Nacional", "Provincias", "Municipios", "Sexo", None, "Periodo", "Total"]

SOURCE_MD = """# INE (Spain) — Censo de Población anual (annual Population Census), municipalities, {year}

- **Publisher**: Instituto Nacional de Estadística (INE), Spain. Operation 463 «Censo de Población» (yearly census
  from 2021, built from the municipal registers and other administrative records; reference date 1 January).
- **Tables** (pages https://www.ine.es/jaxiT3/Tabla.htm?t=<id>):
{tables}
- **Files served**: {csv_url} (full table, all years, three sexes; Last-Modified {modified}). Only the lines with
  `Periodo` = {year} and `Sexo` = `Total` are kept, unchanged (UTF-8 with BOM, although the server declares ISO-8859-15; `;`-separated, header first), in
  `<id>_total_{year}.csv.gz` (git-ignored: regenerate with `pipeline/download_ine_spain_censo_anual.py`).
- **Category labels**: Tempus3 API `{api}/VALORES_GRUPOSTABLA/<id>/<group>` in the Spanish (ES) and English (EN)
  editions (same value ids): `<id>_categories_es.json`, `<id>_categories_en.json`.
- **Download date**: {today}
- **Reference date**: 1 January {year} (newest `Periodo` in the tables on the download date).
- **Licence / reuse**: INE open data (www.ine.es/datosabiertos, also on datos.gob.es), reusable under INE's
  conditions of reuse (https://www.ine.es/dyngs/AYU/index.htm?cid=1304: free reuse citing INE as the source).
- **Universe**: resident population.
- **Files** (SHA-256):
{files}
"""


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stream_extract(table: int) -> tuple[Path, int, str, int]:
    """Stream the full CSV, keep the header and the sex-Total lines of the newest year; write them gzipped."""
    url = CSV_URL.format(t=table)
    by_year: dict[int, list[bytes]] = {}
    header = None
    with requests.get(url, stream=True, timeout=600) as r:
        r.raise_for_status()
        modified = r.headers.get("Last-Modified", "unknown")
        for raw in r.iter_lines():
            if header is None:
                header = raw
                cols = raw.decode(ENCODING).split(";")
                if len(cols) != len(HEADER) or any(h and h != c for h, c in zip(HEADER, cols)):
                    raise RuntimeError(f"table {table}: unexpected header {cols}")
                continue
            parts = raw.split(b";")
            if len(parts) != len(HEADER) or parts[3] != b"Total":
                continue
            y = int(parts[5])
            if not by_year or y > max(by_year):
                by_year = {y: []}          # a newer year: drop the older lines kept so far
            if y in by_year:
                by_year[y].append(raw)
    year = max(by_year)
    path = OUT / f"{table}_total_{year}.csv.gz"
    for old in OUT.glob(f"{table}_total_*.csv.gz"):
        old.unlink()
    with gzip.GzipFile(path, "wb", mtime=0) as f:
        f.write(header + b"\n")
        for line in by_year[year]:
            f.write(line + b"\n")
    return path, year, modified, len(by_year[year])


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    years, files, modified = set(), [], set()
    for t, (desc, group) in TABLES.items():
        path, year, mod, n = stream_extract(t)
        years.add(year)
        modified.add(mod)
        files.append(f"  - `{path.name}` — {sha(path)}")
        for lang in ("es", "en"):
            r = requests.get(f"{API.format(lang=lang.upper())}/VALORES_GRUPOSTABLA/{t}/{group}", timeout=120)
            r.raise_for_status()
            try:
                vals = json.loads(r.content.decode("utf-8"))
            except UnicodeDecodeError:
                vals = json.loads(r.content.decode("latin-1"))
            p = OUT / f"{t}_categories_{lang}.json"
            p.write_text(json.dumps(vals, ensure_ascii=False, indent=0), encoding="utf-8")
            files.append(f"  - `{p.name}` — {sha(p)}")
        print(f"{t}: {n} lines of {year} -> {path.name}")
    if len(years) != 1:
        raise RuntimeError(f"tables of different years: {sorted(years)}")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        year=years.pop(), csv_url=CSV_URL.format(t="<id>"), modified=", ".join(sorted(modified)),
        api=API.format(lang="<ES|EN>"), today=date.today().isoformat(),
        tables="\n".join(f"  - {t}: {d}" for t, (d, _) in TABLES.items()), files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
