"""Download the Albanian 2011 census tables by prefecture on ethnicity, religion, mother tongue, citizenship and
country of birth from INSTAT's PX-Web database (no key), for the timeline (QUESTIONS.md Q84).

Folder "Census 2011 -> Prefecture level data" (START__Census2011__Census_Prefecture): tables 1.1.12 (ethnic and
cultural affiliation), 1.1.13 (religious affiliation), 1.1.14 (mother tongue), 1.1.11 (citizenship) and 1.1.3
(country of birth), for the 12 prefectures. The JSON API is disabled, so each table is fetched through the web form,
as for the 2023 census (download_instat_albania.py): every value of every variable selected, then the JSON-stat file
of the table view, in English and Albanian. Saved as-is to data/raw/albania/instat_census2011_timeline/ with a
SOURCE.md; licence unclear (as for 2023), so the JSON files are not versioned (.gitignore).

Usage: .venv\\Scripts\\python.exe pipeline/download_instat_albania_census2011_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_instat_albania import SHOW_TABLE, Form  # noqa: E402

BASE = "https://databaza.instat.gov.al:8083/pxweb/{lang}/DST/START__Census2011__Census_Prefecture/{table}/"
OUT_DIR = schema.RAW_DIR / "albania" / "instat_census2011_timeline"
TABLES = {
    "Census_P_1112": "1.1.12 Resident population by ethnic and cultural affiliation 2011 (by prefecture)",
    "Census_P_1113": "1.1.13 Resident population by religion affiliation 2011 (by prefecture)",
    "CENSUS_P_1114": "1.1.14 Resident population by mother tongue 2011 (by prefecture)",
    "CENSUS_P_1111": "1.1.11 Resident population by citizenship and sex 2011 (by prefecture)",
    "CENSUS_P_1103": "1.1.3 Resident population by sex, age group and country of birth 2011 (by prefecture)",
}
LANGS = ("en", "sq")

SOURCE_MD = """# INSTAT — Population and Housing Census 2011, prefecture level data (Institute of Statistics, Albania; timeline)

- **Database**: INSTAT PX-Web, Census 2011 → Prefecture level data (folder `START__Census2011__Census_Prefecture`):
  {base}
  (JSON API disabled; tables downloaded through the web form, all values selected, as JSON-stat:
  `pipeline/download_instat_albania_census2011_timeline.py`)
- **Download date**: {date}
- **Licence**: not clear, as for the 2023 census (see data/raw/albania/instat_census2023/SOURCE.md): shown citing
  the source; **raw files not versioned**; permission to be requested before launch (Phase 7). Source: INSTAT,
  Population and Housing Census 2011.
- **Reference date**: 1 October 2011 (census moment). Ethnic and cultural affiliation and religious affiliation
  were voluntary questions; the tables publish "Prefer not to answer" and "Not relevant/not stated".
- **Tables** (`<table>.<lang>.json`, `en` English labels, `sq` Albanian labels; same codes):
{tables}
- **Geography**: the 12 prefectures (qarqe) = NUTS 3 (NUTS2024 AL011–AL035). The 2015 territorial reform merged the
  communes into 61 municipalities inside the prefectures; no change of prefecture boundaries is recorded
  (Statoids, "Counties of Albania", https://www.statoids.com/ual.html, checked {date}).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_instat_albania_census2011_timeline.py`.
"""


def fetch(table: str, lang: str) -> bytes:
    url = BASE.format(lang=lang, table=table)
    s = requests.Session()
    s.headers["User-Agent"] = "census-globe-pipeline"
    r = s.get(url, timeout=120)
    r.raise_for_status()
    form = Form()
    form.feed(r.text)
    data = list(form.inputs.items())
    for name, values in form.selects.items():
        if name.endswith("ValuesListBox"):
            data += [(name, v) for v in values]
    data.append((SHOW_TABLE, "Show table"))
    r = s.post(url, data=data, timeout=300)
    r.raise_for_status()
    if "tableViewLayout" not in r.url:
        raise ValueError(f"{table} {lang}: table view not reached ({r.url})")
    r = s.get(r.url.split("?")[0] + "?downloadfile=FileTypeJsonStat", timeout=300)
    r.raise_for_status()
    json.loads(r.content.decode("utf-8-sig"))  # fail loudly if not JSON
    return r.content


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for table, desc in TABLES.items():
        for lang in LANGS:
            content = fetch(table, lang)
            out = OUT_DIR / f"{table}.{lang}.json"
            out.write_bytes(content)
            lines.append(f"  - `{out.name}`: {desc} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
            print(out.name, len(content), "bytes")
            time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(base=BASE.format(lang="en", table="<table>"), date=dt.date.today().isoformat(),
                         tables="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
