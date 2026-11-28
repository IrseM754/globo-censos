"""Download North Macedonia's population estimates at 31 December from the MakStat PxWeb API (SSO, no key).

For the F2 total-population field (QUESTIONS.md Q58.3). Database "Population estimates based on the Census 2021",
folder "Population estimates on 31 December based on the Census 2021":
  31122021_MKD_Za_PX.px  Total estimated resident population of the Republic of North Macedonia, 31 December
  31122021_Reg_Za_PX.px  ... by region (the 8 statistical regions), 31 December
  31122021_Ops_Za_PX.px  ... by municipality (80 municipalities), 31 December
Each: metadata and a JSON-stat 2 extract with age = total, sex = total, newest year, every region/municipality, in
English and in Macedonian (the Macedonian municipality names match the GISCO LAU 2024 catalogue). Saved as-is to
data/raw/severna_makedonija/makstat_population/ with a SOURCE.md (SHA-256 recorded). Not versioned, like the census
extracts (no clear reuse licence; QUESTIONS.md Q15): regenerate with this script.

Usage:  .venv\\Scripts\\python.exe pipeline/download_makstat_population.py
pipeline/population_makstat_north_macedonia.py reads it.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_makstat_north_macedonia import call, save  # noqa: E402

API = ("https://makstat.stat.gov.mk/PXWeb/api/v1/{lang}/MakStat/Naselenie/ProcenkiNaselenie/ProcenkiPopis2021/"
       "Proceni31Dekemvri/")
OUT_DIR = schema.RAW_DIR / "severna_makedonija" / "makstat_population"
TABLES = {"MKD": "31122021_MKD_Za_PX.px", "Reg": "31122021_Reg_Za_PX.px", "Ops": "31122021_Ops_Za_PX.px"}
TOTAL_DIMS = ("Age", "Sex")   # fixed to their first value ("Age - Total", "Sex - total")

SOURCE_MD = """# MakStat — Population estimates on 31 December based on the Census 2021 (State Statistical Office of the Republic of North Macedonia)

- **API**: MakStat PxWeb, {api} (database "Population estimates based on the Census 2021", folder "Population
  estimates on 31 December based on the Census 2021"); English (`en`) and Macedonian (`mk`).
- **Tables**: 31122021_MKD_Za_PX (Republic), 31122021_Reg_Za_PX (8 statistical regions), 31122021_Ops_Za_PX
  (80 municipalities): "Total estimated resident population of the Republic of North Macedonia[, by region | by
  municipality], 31 December". Selection: age total, sex total, year {year} (newest).
- **Download date**: {date}
- **Reference date**: 31 December {year}.
- **Raw files not versioned** (no reuse licence found; QUESTIONS.md Q15, CLAUDE.md): regenerate with
  `pipeline/download_makstat_population.py`. Only the totals are shown, citing the SSO.
- **Licence**: SSO terms of use — see QUESTIONS.md Q15 (to be confirmed).
- **Files**:
{files}
"""


def query(meta: dict, year: str) -> dict:
    q = []
    for v in meta["variables"]:
        if v["text"].strip() in TOTAL_DIMS:
            values = v["values"][:1]
        elif v.get("time"):
            values = [year]
        else:
            values = v["values"]
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    return {"query": q, "response": {"format": "json-stat2"}}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    years = set()
    for key, table in TABLES.items():
        meta_en = None
        for lang in ("en", "mk"):
            url = API.format(lang=lang) + table
            r = call("GET", url)
            save(OUT_DIR / f"{key}.meta.{lang}.json", r.content, lines, url)
            meta = json.loads(r.content.decode("utf-8-sig"))
            meta_en = meta_en or meta
            year = max(next(v for v in meta_en["variables"] if v.get("time"))["values"])
            years.add(year)
            r = call("POST", url, json=query(meta_en, year))
            save(OUT_DIR / f"{key}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    if len(years) != 1:
        raise SystemExit(f"the tables have different newest years: {years}")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|mk}"), date=dt.date.today().isoformat(), year=years.pop(),
                         files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
