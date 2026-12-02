r"""Download Estonia's 2000 and 2011 census figures (Statistics Estonia PxWeb, "Population and housing censuses:
comparative data", tables RLV*), for the timeline (QUESTIONS.md Q84).

The comparative tables republish the 2000 and 2011 censuses in today's administrative division (the 2017 reform:
79 municipalities, 15 counties, NUTS 3 2021), so their sub-national rows match the project's boundaries exactly;
the original 2000/2011 tables (RL2xx, RL04xx) use the old municipalities and county borders and are not used.

Tables (sex = total, age group = total, dwelling = total; years 2000 and 2011 only, 2021 is in stat_census2021):
  RLV452  persons aged 15+ by religion and place of residence (administrative unit)   2000, 2011
  RLV801  population by ethnic nationality (4 items) and place of residence (county)  2011
  RLV428  population by ethnic nationality (whole country, full list)                 2000, 2011
  RLV431  population by mother tongue (whole country, full list)                      2000, 2011
  RLV421  population by citizenship (whole country, by country)                       2000, 2011
  RLV501  population by country of birth (whole country)                              2000, 2011

For each table: metadata and a JSON-stat 2 extract, in English and in Estonian. Licence CC BY-SA 4.0 (as for the
other Statistics Estonia sources).

Usage:  .venv\Scripts\python.exe pipeline/download_stat_estonia_census_timeline.py
Writes data/raw/estonia/stat_census_timeline/<table>.{meta.,}{en,et}.json and SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_stat_estonia as base  # noqa: E402

OUT_DIR = schema.RAW_DIR / "estonia" / "stat_census_timeline"
YEARS = {"2000", "2011"}
TABLES = {
    "RLV452": "religion (persons aged 15 and over), by administrative unit, 2000 and 2011",
    "RLV801": "ethnic nationality (4 items), by county, 2011",
    "RLV428": "ethnic nationality, whole country, 2000 and 2011",
    "RLV431": "mother tongue, whole country, 2000 and 2011",
    "RLV421": "citizenship, whole country, 2000 and 2011",
    "RLV501": "country of birth, whole country, 2000 and 2011",
}
# Dimensions fixed to their first item (the total).
TOTAL_DIMS = ("Sugu", "Vanuserühm", "Eluruumi tüüp ja kasutamise alus")
YEAR_DIM = "Aasta"
# The API path is case-sensitive: file name of each table as listed by the API.
FILES = {"RLV452": "RLV452.PX", "RLV801": "RLV801.px", "RLV428": "RLV428.px", "RLV431": "RLV431.px",
         "RLV421": "RLV421.px", "RLV501": "RLV501.PX"}

SOURCE_MD = """# Statistics Estonia — Population and Housing Censuses 2000 and 2011 (comparative data, RLV tables)

- **API**: Statistics Estonia PxWeb, {api}; English (`en`) and Estonian (`et`).
- **Download date**: {date}
- **Licence**: Creative Commons BY-SA 4.0 — "Statistics Estonia's open data can be shared under Creative Commons (CC)
  licence BY-SA 4.0" (statement on https://andmed.stat.ee/en/stat). Source cited as: Statistics Estonia, Population
  and Housing Censuses 2000 and 2011 (comparative data). Derived data are shared under the same licence.
- **Reference dates**: census moment 31 March 2000 (2000 census) and 31 December 2011 (2011 census).
- **Geography**: the comparative tables give the 2000 and 2011 figures in today's administrative division (after the
  2017 administrative reform): NUTS 3 2021 regions, the 15 counties and the 79 municipalities.
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with sex,
  age group and dwelling = total and years 2000/2011 only; regenerate with
  `pipeline/download_stat_estonia_census_timeline.py`):
{tables}
- **Files**:
{files}
- **Use**: older census figures for the timeline (QUESTIONS.md Q84); transform:
  `pipeline/transform_stat_estonia_census_timeline.py`.
"""


def query_for(meta: dict) -> dict:
    q = []
    for v in meta["variables"]:
        if v["code"] in TOTAL_DIMS:
            values = v["values"][:1]
        elif v["code"] == YEAR_DIM:
            values = [c for c, t in zip(v["values"], v["valueTexts"]) if t in YEARS]
        else:
            values = v["values"]
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    return {"query": q, "response": {"format": "json-stat2"}}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for tid in TABLES:
        for lang in ("en", "et"):
            url = base.API.format(lang=lang, table=FILES[tid])
            r = base.call("GET", url)
            base.save(OUT_DIR / f"{tid}.meta.{lang}.json", r.content, lines, url)
            meta = json.loads(r.content.decode("utf-8-sig"))
            r = base.call("POST", url, json=query_for(meta))
            base.save(OUT_DIR / f"{tid}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=base.API.format(lang="{en|et}", table="<table>.PX"), date=dt.date.today().isoformat(),
                         tables="\n".join(f"  - {t}: {d}" for t, d in TABLES.items()), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
