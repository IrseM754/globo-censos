r"""Download Latvia's 2000 and 2011 census tables on ethnicity, citizenship and country of birth (CSP, PxWeb API
data.stat.gov.lv, archive database OSP_OD), for the timeline (QUESTIONS.md Q84).

Tables (every territorial unit; sex = total, age = total where the table has them):
  tsk2011/TSG11-060  population by territory and ethnicity, 1 March 2011
  tsk2011/TSG11-051  population by territory and citizenship, 1 March 2011
  tsk2011/TSG11-061  population by territory, ethnicity (= total) and country of birth, 1 March 2011
  tsk2000/TSK00-104  ethnic composition of the population by city under state jurisdiction and district, 31 March 2000
The 2000 mother-tongue table (TSK00-105) only says whether the mother tongue is that of the person's own ethnicity,
not which language it is, so it is not used; neither census asked religion.

Metadata + JSON-stat 2 extract in English and Latvian, saved as-is to data/raw/latvija/csp_census_timeline/ with a
SOURCE.md (SHA-256 recorded). No reuse licence found (as for csp_census2011, QUESTIONS.md Q17): raw files not
versioned; regenerate with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_csp_latvia_census_timeline.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_csp_latvia import call, save  # noqa: E402  (same API, pacing and SHA-256 logging)

API = "https://data.stat.gov.lv/api/v1/{lang}/OSP_OD/tautassk/taut/{path}"
OUT_DIR = schema.RAW_DIR / "latvija" / "csp_census_timeline"
# table path -> {dimension code: fixed values}; every other dimension: all values
TABLES = {
    "tsk2011/TSG11-060.px": {},
    "tsk2011/TSG11-051.px": {"Dzimums": ["T"], "Vecums (pilni gadi)": ["TOTAL"]},
    "tsk2011/TSG11-061.px": {"Dzimums": ["T"], "Tautība": ["TOTAL"]},
    "tsk2000/TSK00-104.px": {},
}

SOURCE_MD = """# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — Population and Housing Censuses 2000 and 2011

- **API**: PxWeb, {api}; English (`en`) and Latvian (`lv`).
- **Tables**: TSG11-060 (ethnicity by territory, 1 March 2011), TSG11-051 (citizenship by territory, sex = total,
  age = total, 1 March 2011), TSG11-061 (country of birth by territory, ethnicity = total, sex = total, 1 March 2011),
  TSK00-104 (ethnic composition by city under state jurisdiction and district, 31 March 2000).
- **Download date**: {date}
- **Reference dates**: census of 31 March 2000 and census of 1 March 2011.
- **Licence**: no reuse licence found on the portal (QUESTIONS.md Q17). Shown citing the source: Official Statistics
  Portal of Latvia, Central Statistical Bureau, Population and Housing Censuses 2000 and 2011. **Raw files not
  versioned**: regenerate with `pipeline/download_csp_latvia_census_timeline.py`.
- **Files**:
{files}
- Transform: `pipeline/transform_csp_latvia_census_timeline.py` (country and the seven cities under state
  jurisdiction only: the other units of 2000 and 2011 predate the 2009 and 2021 reforms).
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for path, fixed in TABLES.items():
        name = Path(path).stem
        query = None
        for lang in ("en", "lv"):
            url = API.format(lang=lang, path=path)
            r = call("GET", url)
            save(OUT_DIR / f"{name}.meta.{lang}.json", r.content, lines, url)
            if query is None:  # codes are language-independent
                meta = json.loads(r.content.decode("utf-8-sig"))
                missing = set(fixed) - {v["code"] for v in meta["variables"]}
                if missing:
                    raise SystemExit(f"{path}: dimensions not found {missing}")
                query = {"query": [{"code": v["code"], "selection": {"filter": "item",
                                                                      "values": fixed.get(v["code"], v["values"])}}
                                   for v in meta["variables"]],
                         "response": {"format": "json-stat2"}}
            r = call("POST", url, json=query)
            save(OUT_DIR / f"{name}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|lv}", path="<table>"), date=dt.date.today().isoformat(),
                         files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
