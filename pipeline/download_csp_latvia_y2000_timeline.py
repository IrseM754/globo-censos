r"""Download the year-2000 figures of Latvia that CSP publishes besides the 2000 census ethnicity table already used
(download_csp_latvia_census_timeline.py), for the first position of the timeline (QUESTIONS.md Q125).

PxWeb API data.stat.gov.lv, time period 2000 only, every other dimension in full:
  OSP_PUB/POP/IR/IRV/IRV010   usually resident population by citizenship (country detail), whole country
  OSP_PUB/POP/IR/IRV/IRV050   population by country of birth (country detail), whole country
  OSP_PUB/POP/IR/IRV/RIG030   population by citizenship (4 items) in regions, cities, municipalities... in the
                              boundaries in force at the beginning of 2026 (experimental statistics); numbers only
  OSP_PUB/POP/IR/IRE/RIG040   the same by ethnicity (experimental statistics); numbers only
  OSP_OD/tautassk/taut/tsk2000/TSK00-106   2000 census: population by mother tongue (Latvian / Russian / other) and
                              language skills, cities under state jurisdiction and districts
The tables' own notes say what "2000" is (Population and Housing Census data of 31.03.2000); the transform reads the
reference date from those notes and never assumes it.

Metadata + JSON-stat 2 extract in English and Latvian, saved as-is to data/raw/latvija/csp_y2000_timeline/ with a
SOURCE.md (SHA-256 recorded). No reuse licence found on the portal (as for the other CSP sources, QUESTIONS.md Q17):
raw files not versioned; regenerate with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_csp_latvia_y2000_timeline.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_csp_latvia import call, save  # noqa: E402  (same API, pacing and SHA-256 logging)

API = "https://data.stat.gov.lv/api/v1/{lang}/{path}"
OUT_DIR = schema.RAW_DIR / "latvija" / "csp_y2000_timeline"
YEAR = "2000"
# file stem -> (API path, {dimension code: fixed values})
TABLES = {
    "IRV010": ("OSP_PUB/POP/IR/IRV/IRV010", {"TIME": [YEAR]}),
    "IRV050": ("OSP_PUB/POP/IR/IRV/IRV050", {"TIME": [YEAR]}),
    "RIG030": ("OSP_PUB/POP/IR/IRV/RIG030", {"TIME": [YEAR], "ContentsCode": ["RIG030"]}),
    "RIG040": ("OSP_PUB/POP/IR/IRE/RIG040", {"TIME": [YEAR], "ContentsCode": ["RIG040"]}),
    "TSK00-106": ("OSP_OD/tautassk/taut/tsk2000/TSK00-106.px", {}),
}

SOURCE_MD = """# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — year-2000 figures

- **API**: PxWeb, {api}; English (`en`) and Latvian (`lv`).
- **Tables** (time period 2000 only):
  - IRV010 "Usually resident population by citizenship at the beginning of year" (whole country, by country);
  - IRV050 "Population by country of birth at the beginning of year" (whole country, by country);
  - RIG030 "Population in regions, cities, municipalities, towns, rural territories (based on the boundaries in
    force at the beginning of 2026), neighbourhoods and densely populated areas by citizenship (experimental
    statistics)", indicator Number;
  - RIG040 the same by ethnicity (experimental statistics), indicator Number;
  - TSK00-106 "Population by mother tongue and more widespread language skills" (Population and Housing Census
    2000, archive database OSP_OD).
- **Download date**: {date}
- **Reference date**: the notes inside the IRV010 and IRV050 files state "Population and Housing Census data on
  31.03.2000." for the year 2000; TSK00-106 belongs to the folder "Population and Housing Census 2000" of the
  portal. RIG030 and RIG040 are labelled by CSP as experimental statistics in the boundaries of 2026.
- **Licence**: no reuse licence found on the portal (QUESTIONS.md Q17). Shown citing the source: Official Statistics
  Portal of Latvia, Central Statistical Bureau. **Raw files not versioned**: regenerate with
  `pipeline/download_csp_latvia_y2000_timeline.py`.
- **Files**:
{files}
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_csp_latvia_y2000_timeline.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for name, (path, fixed) in TABLES.items():
        query = None
        for lang in ("en", "lv"):
            url = API.format(lang=lang, path=path)
            r = call("GET", url)
            save(OUT_DIR / f"{name}.meta.{lang}.json", r.content, lines, url)
            if query is None:  # codes are language-independent
                meta = json.loads(r.content.decode("utf-8-sig"))
                for v in meta["variables"]:
                    if not set(fixed.get(v["code"], [])) <= set(v["values"]):
                        raise SystemExit(f"{path}: {v['code']} has no {fixed[v['code']]}")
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
        SOURCE_MD.format(api=API.format(lang="{en|lv}", path="<database>/<table>"), date=dt.date.today().isoformat(),
                         files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
