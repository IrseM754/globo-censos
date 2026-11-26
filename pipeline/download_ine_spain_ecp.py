"""Download Spain's Continuous Population Statistics (INE, Estadística Continua de Población, ECP), newest date.

Newest official figures for Spain (QUESTIONS.md Q58): population by nationality and by country of birth at
1 January of the latest year, from the INE Tempus3 JSON API (no key). All ages, both sexes; latest period only.

Tables (INE ids):
  56936  nationality, detailed (about 60 countries + "other ... " rows), whole of Spain
  56937  country of birth, detailed, whole of Spain
  77019  nationality, groups of countries, autonomous communities and cities (= NUTS 2)
  77023  nationality, groups of countries, provinces (= NUTS 3 except the Balearic and Canary Islands)
  56943  place of birth, groups of countries, autonomous communities and cities
  56948  place of birth, groups of countries, provinces

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_spain_ecp.py
Writes data/raw/espana/ine_ecp/<id>.json (Spanish edition) and <id>_en.json (INE's English edition, for the English
category labels), series with metadata as served, + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date, datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "espana" / "ine_ecp"
API = "https://servicios.ine.es/wstempus/js/ES"
API_EN = "https://servicios.ine.es/wstempus/js/EN"
TABLES = {
    56936: "nationality, detailed, Spain",
    56937: "country of birth, detailed, Spain",
    77019: "nationality, groups of countries, autonomous communities and cities",
    77023: "nationality, groups of countries, provinces",
    56943: "place of birth, groups of countries, autonomous communities and cities",
    56948: "place of birth, groups of countries, provinces",
}
# Filters: variable 356 (five-year age group) = 15668 "Todas las edades"; variable 18 (sex) = 451 "Total".
FILTERS = [("tv", "356:15668"), ("tv", "18:451")]

SOURCE_MD = """# INE (Spain) — Estadística Continua de Población (ECP), population at {ref}

- **Publisher**: Instituto Nacional de Estadística (INE), Spain.
- **API**: {api}/DATOS_TABLA/<id>?nult=1&tip=AM&tv=356:15668&tv=18:451 (latest period, all ages, both sexes,
  series with metadata). Table pages: https://www.ine.es/jaxiT3/Tabla.htm?t=<id>
- **Tables**:
{tables}
- **Download date**: {today}
- **Reference date**: {ref} (latest period served by the API on the download date).
- **Licence / reuse**: INE open data (www.ine.es/datosabiertos, also on datos.gob.es), reusable under INE's
  conditions of reuse (https://www.ine.es/dyngs/AYU/index.htm?cid=1304: free reuse citing INE as the source).
- **Universe**: resident population (ECP, based on the municipal registers and other administrative sources).
- **Files** (SHA-256):
{files}
"""


def ref_date(fecha) -> str:
    """ISO date of a data point: epoch milliseconds (tip=A) or an ISO string (tip=AM)."""
    if isinstance(fecha, (int, float)):
        return datetime.fromtimestamp(fecha / 1000).date().isoformat()
    return str(fecha)[:10]


def fetch(table: int, api: str = API) -> list:
    params = [("nult", "1"), ("tip", "AM")] + FILTERS
    r = requests.get(f"{api}/DATOS_TABLA/{table}", params=params, timeout=300)
    r.raise_for_status()
    data = json.loads(r.content)
    if not isinstance(data, list):
        raise RuntimeError(f"table {table}: unexpected answer {str(data)[:200]}")
    return data


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    refs, files = set(), []
    for t, desc in TABLES.items():
        data = fetch(t)
        path = OUT / f"{t}.json"
        path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
        for s in data:
            for d in s["Data"]:
                refs.add(ref_date(d["Fecha"]))
        en = OUT / f"{t}_en.json"
        en.write_text(json.dumps(fetch(t, API_EN), ensure_ascii=False, indent=0), encoding="utf-8")
        for f in (path, en):
            files.append(f"  - `{f.name}` — {hashlib.sha256(f.read_bytes()).hexdigest()}")
        print(f"{t}: {len(data)} series -> {path.name}")
    if len(refs) != 1:
        raise RuntimeError(f"tables have different reference dates: {sorted(refs)}")
    ref = refs.pop()
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        ref=ref, api=API, today=date.today().isoformat(),
        tables="\n".join(f"  - {t}: {d}" for t, d in TABLES.items()), files="\n".join(files)), encoding="utf-8")
    print("reference date", ref)
    return 0


if __name__ == "__main__":
    sys.exit(main())
