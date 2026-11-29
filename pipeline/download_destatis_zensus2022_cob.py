"""Download country of birth by Kreis and by Gemeinde of the German Zensus 2022 from the Zensusdatenbank
(QUESTIONS.md Q75 = B: the user stores a token of the database's API in the environment variable ZENSUS_TOKEN,
never in the repository).

Database: https://ergebnisse.zensus2022.de (GENESIS web service, REST API 2020). Table search works with the guest
account, but table metadata and data need a registered account (checked 2026-11-29: `metadata/table` answers code 15
"nicht berechtigt" to GAST). Found with the guest search:
  1000A-1016  Personen: Geburtsländer                    (every country of birth)
  1000A-1014  Personen: Geburtsland (Gruppen)            (published groups; kept as a check of the totals)
Regional variables of the 15 May 2022 territory: GEOLK4 "Landkreise u. krsfr. Städte (Stand 15.05.22)" (400 units,
= NUTS 3 2024 by AGS) and GEOGM4 "Gemeinden (Gebietsstand 15.05.2022)" (10 787 units). Licence of the database:
Datenlizenz Deutschland – Namensnennung – Version 2.0 ("© Statistische Ämter des Bundes und der Länder,
Deutschland, 2026"), so the files are versioned.

What it does: logincheck; `metadata/table` of each table (saved, to see its variables and the regional keys the
table really offers); `data/tablefile` (flat CSV "ffcsv", all values) per table x regional variable. Large tables are
produced as a background job by GENESIS: if the answer says so, the request is repeated with job=true, the job is
polled in `catalogue/jobs` and fetched with `data/resultfile`. Every answer that is not a CSV is saved next to the
others (`*.error.json`) and the script stops with its message.

STATUS: written 2026-11-29 without a token, so never run against the data services. The first run with the token
may need adjusting (headers, parameter names, job names); see the saved error answers.

Usage:  set ZENSUS_TOKEN (user environment variable), then
        .venv\\Scripts\\python.exe pipeline/download_destatis_zensus2022_cob.py
Writes data/raw/deutschland/destatis_zensus2022_cob/  (<table>.meta.json, <table>_<regvar>.csv, SOURCE.md)
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://ergebnisse.zensus2022.de/api/rest/2020"
OUT = schema.RAW_DIR / "deutschland" / "destatis_zensus2022_cob"
TABLES = {"1000A-1016": "Personen: Geburtsländer", "1000A-1014": "Personen: Geburtsland (Gruppen)"}
REGIONAL = {"GEOLK4": "Landkreise u. krsfr. Städte (Stand 15.05.22)", "GEOGM4": "Gemeinden (Gebietsstand 15.05.2022)"}
JOB_POLL_SECONDS, JOB_MAX_WAIT = 20, 1800

SOURCE_MD = """# Destatis — Zensus 2022: country of birth by Kreis and Gemeinde (Zensusdatenbank)

- **Publisher**: Statistische Ämter des Bundes und der Länder (Zensus 2022), Zensusdatenbank
  https://ergebnisse.zensus2022.de (GENESIS REST API 2020, {api}).
- **Tables**: {tables}
- **Regional variables**: {regional}
- **Reference date**: 15 May 2022 (Zensus 2022 reference day).
- **Download date**: {today}
- **Access**: registered account; API token read from the environment variable `ZENSUS_TOKEN` (never stored).
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (https://www.govdata.de/dl-de/by-2-0),
  "© Statistische Ämter des Bundes und der Länder, Deutschland, 2026".
- **Files** (SHA-256):
{files}
- **Reproduce**: `pipeline/download_destatis_zensus2022_cob.py` (QUESTIONS.md Q75 = B).
"""


class ApiError(RuntimeError):
    pass


def session(token: str) -> requests.Session:
    s = requests.Session()
    # GENESIS 2020: credentials in the headers; a token goes in "username" with an empty password.
    s.headers.update({"username": token, "password": "", "User-Agent": "globo-censos data pipeline"})
    return s


def post(s: requests.Session, service: str, data: dict, timeout: int = 600) -> requests.Response:
    r = s.post(f"{API}/{service}", data={"language": "de", **data}, timeout=timeout)
    r.raise_for_status()
    return r


def status_of(r: requests.Response) -> dict | None:
    """The JSON status of a GENESIS answer, or None when the answer is the data file itself."""
    if "json" not in r.headers.get("Content-Type", "") and not r.text.lstrip().startswith("{"):
        return None
    body = r.json()
    return body.get("Status", body) if isinstance(body, dict) else None


def save_error(name: str, r: requests.Response) -> None:
    path = OUT / f"{name}.error.json"
    path.write_text(r.text, encoding="utf-8")
    raise ApiError(f"{name}: {r.text[:500]} (saved in {path})")


def wait_for_job(s: requests.Session, table: str, started: float) -> str:
    """Name of the finished background job of `table` (catalogue/jobs)."""
    while time.time() - started < JOB_MAX_WAIT:
        r = post(s, "catalogue/jobs", {"selection": f"{table}*", "searchcriterion": "Code", "sortcriterion": "Code"})
        jobs = (r.json().get("List") or [])
        done = [j for j in jobs if "fertig" in str(j.get("State", "")).lower()]
        if done:
            return done[-1]["Code"]
        time.sleep(JOB_POLL_SECONDS)
    raise ApiError(f"{table}: job not finished after {JOB_MAX_WAIT} s")


def tablefile(s: requests.Session, table: str, regvar: str) -> bytes:
    params = {"name": table, "area": "all", "compress": "false", "format": "ffcsv", "regionalvariable": regvar}
    r = post(s, "data/tablefile", params)
    st = status_of(r)
    if st is None:
        return r.content
    if "job" not in json.dumps(st, ensure_ascii=False).lower():
        save_error(f"{table}_{regvar}", r)
    started = time.time()
    r = post(s, "data/tablefile", {**params, "job": "true"})
    job = wait_for_job(s, table, started)
    r = post(s, "data/resultfile", {"name": job, "area": "all", "compress": "false", "format": "ffcsv"})
    if status_of(r) is not None:
        save_error(f"{table}_{regvar}", r)
    return r.content


def main() -> int:
    token = os.environ.get("ZENSUS_TOKEN", "").strip()
    if not token:
        print("ZENSUS_TOKEN is not set: register at https://ergebnisse.zensus2022.de, create an API token and store it "
              "in the user environment variable ZENSUS_TOKEN (QUESTIONS.md Q75 = B).")
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    s = session(token)
    r = post(s, "helloworld/logincheck", {})
    if "erfolgreich" not in r.text.lower() and "success" not in r.text.lower():
        save_error("logincheck", r)
    files = []
    for table in TABLES:
        r = post(s, "metadata/table", {"name": table})
        if (r.json().get("Status") or {}).get("Code", 0) not in (0, 22):
            save_error(f"{table}.meta", r)
        meta = OUT / f"{table}.meta.json"
        meta.write_text(json.dumps(r.json(), ensure_ascii=False, indent=1), encoding="utf-8")
        files.append(meta)
        for regvar in REGIONAL:
            path = OUT / f"{table}_{regvar}.csv"
            path.write_bytes(tablefile(s, table, regvar))
            files.append(path)
            print(f"{path.name}: {path.stat().st_size} bytes")
    listing = "\n".join(f"  - `{p.name}` — {hashlib.sha256(p.read_bytes()).hexdigest()}" for p in files)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        api=API, today=date.today().isoformat(), files=listing,
        tables="; ".join(f"{k} «{v}»" for k, v in TABLES.items()),
        regional="; ".join(f"{k} «{v}»" for k, v in REGIONAL.items())), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
