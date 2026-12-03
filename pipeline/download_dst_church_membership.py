"""Download Denmark's population by membership of the National Church (Folkekirken) from DST, newest periods.

Newest official figures for religion in Denmark (QUESTIONS.md Q58): membership of the Evangelical Lutheran National
Church as recorded in the Central Person Register (CPR), published by Statistics Denmark (DST) in StatBank, API
https://api.statbank.dk/v1 (no key). Statistics Denmark publishes no breakdown by other religious communities, so
the table is a partition of the whole population into members / non-members. Two sources, each with its own
reference date and SOURCE.md:
  danmark/dst_church            KM6  Population 1 January by municipality, sex, age and membership of the National
                                     Church - newest year, every municipality (the 99 municipalities; the table has
                                     no national total), sex and age eliminated (= totals)
  danmark/dst_church_quarterly  KM1  Population at the first day of the quarter by parish and membership of the
                                     National Church - newest quarter, parish eliminated (= the whole country; the
                                     parishes are not used: some span several municipalities)

Data are requested in Danish (lang=da, the published original names, rule 3); the English table information
(lang=en) is kept next to them for the English labels.

Usage:  .venv\\Scripts\\python.exe pipeline/download_dst_church_membership.py
Writes data/raw/danmark/dst_church[_quarterly]/<TABLE>.meta.{da,en}.json (tableinfo) and <TABLE>.csv (StatBank CSV
with codes and labels, as served) + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://api.statbank.dk/v1"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
# source dir -> (table, variable selection, title, selection text, reference text); the time variable is added
# with the newest period. Variables left out are eliminated by StatBank (totals).
TABLES = {
    "dst_church": ("KM6", {"KOMK": ["*"], "FKMED": ["*"]},
                   "Population 1 January by municipality, sex, age and membership of the National Church",
                   "every municipality (99), sex and age eliminated (totals), both membership categories",
                   "1 January {period}"),
    "dst_church_quarterly": ("KM1", {"FKMED": ["*"]},
                             "Population at the first day of the quarter by parish and membership of the National "
                             "Church",
                             "parish eliminated (= whole country), both membership categories",
                             "first day of quarter {period}"),
}

SOURCE_MD = """# DST (Statistics Denmark) — {table}: {title}, {period}

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: {table} — {title} (https://www.statbank.dk/{table})
- **API**: {api}/data (POST, CSV with codes and labels, lang=da = original Danish names); table metadata from
  {api}/tableinfo/{table} in Danish and English (English labels).
- **Selection**: period {period} (newest on the download date), {selection}.
- **Download date**: {today}
- **Reference date**: {reference} (persons in the Central Person Register by membership of the National Church,
  Folkekirken).
- **Licence**: DST open data, free reuse with source attribution
  (https://www.dst.dk/en/OmDS/omdatabanken/licens - Creative Commons Attribution 4.0).
- **Files** (SHA-256):
{files}
"""


def fetch(url: str, body: dict | None = None) -> bytes:
    r = (requests.post(url, json=body, headers=HEADERS, timeout=300) if body is not None
         else requests.get(url, headers=HEADERS, timeout=120))
    r.raise_for_status()
    return r.content


def digest(path: Path) -> str:
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    for source, (table, sel, title, selection, reference) in TABLES.items():
        out = schema.RAW_DIR / "danmark" / source
        out.mkdir(parents=True, exist_ok=True)
        metas = []
        for lang in ("da", "en"):
            info = json.loads(fetch(f"{API}/tableinfo/{table}?lang={lang}&format=JSON").decode("utf-8"))
            meta = out / f"{table}.meta.{lang}.json"
            meta.write_text(json.dumps(info, ensure_ascii=False, indent=0), encoding="utf-8")
            metas.append(meta)
            if lang == "da":
                time_var = next(v for v in info["variables"] if v["time"])
                period = time_var["values"][-1]["id"]
        body = {"table": table, "format": "CSV", "lang": "da", "delimiter": "Semicolon",
                "valuePresentation": "CodeAndValue",
                "variables": [{"code": c, "values": v} for c, v in sel.items()]
                + [{"code": time_var["id"], "values": [period]}]}
        content = fetch(f"{API}/data", body)
        csv = out / f"{table}.csv"
        csv.write_bytes(content)
        print(f"{table}: {period}, {len(content.splitlines()) - 1} rows")
        (out / "SOURCE.md").write_text(SOURCE_MD.format(
            table=table, title=title, period=period, api=API, selection=selection, today=date.today().isoformat(),
            reference=reference.format(period=period),
            files="\n".join([digest(m) for m in metas] + [digest(csv)])), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
