r"""Download older years of Denmark's population by citizenship (FOLK1B) and by country of origin (FOLK1C) from DST, for
the timeline (QUESTIONS.md Q84).

Same tables and selection as download_dst_denmark.py (newest quarter), for the first quarter (1 January) of the years
of config/timeline.yaml that StatBank publishes (the tables start in 2008, after the 2007 municipal reform, so every
year has the 98 municipalities of LAU 2024).

Usage:  .venv\Scripts\python.exe pipeline/download_dst_denmark_timeline.py
Writes data/raw/danmark/dst_<table>_timeline/<TABLE>_<year>.csv (StatBank CSV with codes and labels) + SOURCE.md.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_dst_denmark import API, TABLES, digest, fetch  # noqa: E402

TIMELINE_TABLES = ("FOLK1B", "FOLK1C")

SOURCE_MD = """# DST (Statistics Denmark) — {table}: {title}, older years

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: {table} — {title} (https://www.statbank.dk/{table})
- **API**: {api}/data (POST, CSV with codes and labels, lang=en).
- **Selection**: periods {periods} (first quarter: 1 January), {selection}.
- **Download date**: {today}
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest quarter comes from `../dst_{lower}/`.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["years"]
    for table in TIMELINE_TABLES:
        sel, title, selection, _ = TABLES[table]
        out = schema.RAW_DIR / "danmark" / f"dst_{table.lower()}_timeline"
        out.mkdir(parents=True, exist_ok=True)
        info = json.loads(fetch(f"{API}/tableinfo/{table}?lang=en&format=JSON").decode("utf-8"))
        time_var = next(v for v in info["variables"] if v["time"])
        have = {v["id"] for v in time_var["values"]}
        periods = [f"{y}K1" for y in years if f"{y}K1" in have]
        files = []
        for period in periods:
            body = {"table": table, "format": "CSV", "lang": "en", "delimiter": "Semicolon",
                    "valuePresentation": "CodeAndValue",
                    "variables": [{"code": c, "values": v} for c, v in sel.items()]
                    + [{"code": time_var["id"], "values": [period]}]}
            csv = out / f"{table}_{period[:4]}.csv"
            csv.write_bytes(fetch(f"{API}/data", body))
            files.append(digest(csv))
            print(csv.name)
        (out / "SOURCE.md").write_text(SOURCE_MD.format(
            table=table, title=title, periods=", ".join(periods), api=API, selection=selection,
            today=date.today().isoformat(), lower=table.lower(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
