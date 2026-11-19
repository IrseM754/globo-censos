"""Download Latvia's 2011 census table on the language mostly spoken at home, country total (CSP, PxWeb API
data.stat.gov.lv, archive database OSP_OD, no key).

QUESTIONS.md Q17.2 = A: Latvia has no 2021 census tables on language (register-based census), so the
language mode uses the 2011 census, at country level only (the 2011 counties predate the 2021 reform), with
its year visible. Table TSG11-07 (territorial unit LV, sex = total, age = total, number, every language), in
English and Latvian, metadata + JSON-stat 2 extract, saved as-is to data/raw/latvija/csp_census2011/ with a
SOURCE.md (SHA-256 recorded). No reuse licence found (Q17): raw files not versioned.

Usage: python download_csp_latvia_census2011.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_csp_latvia import call, save  # noqa: E402  (same API, pacing and SHA-256 logging)

API = "https://data.stat.gov.lv/api/v1/{lang}/OSP_OD/tautassk/taut/tsk2011/TSG11-07.px"
OUT_DIR = schema.RAW_DIR / "latvija" / "csp_census2011"
# dimension code -> selected values (None = every value)
SELECT = {"Teritoriālā vienība": ["LV"], "Dzimums": ["T"], "Mājās pārsvarā lietotā valoda": None,
          "Skaits, īpatsvars": ["NUMB"], "Vecums (pilni gadi)": ["TOTAL"]}

SOURCE_MD = """# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — Population and Housing Census 2011

- **API**: PxWeb, {api}; English (`en`) and Latvian (`lv`).
- **Table**: TSG11-07 "Resident population in statistical regions, cities under state jurisdiction and counties by
  sex, language mostly spoken at home and age group; on 1 March 2011". Extract: Latvia (LV), sex = total,
  age = total, number, every language (latvian, russian, belarusian, ukrainian, polish, lithuanian, other).
- **Download date**: {date}
- **Reference date**: 1 March 2011 (census). Shown as "census 2011" (QUESTIONS.md Q17.2 = A: country level only).
- **Licence**: no reuse licence found on the portal (QUESTIONS.md Q17). Shown citing the source: Official Statistics
  Portal of Latvia, Central Statistical Bureau, Population and Housing Census 2011. **Raw files not versioned**:
  regenerate with `pipeline/download_csp_latvia_census2011.py`.
- **Files**:
{files}
- Transform: `pipeline/transform_csp_latvia_census2011.py` -> `language_at_home` at NUTS0 LV and NUTS2 LV00.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    query = None
    for lang in ("en", "lv"):
        url = API.format(lang=lang)
        r = call("GET", url)
        save(OUT_DIR / f"TSG11-07.meta.{lang}.json", r.content, lines, url)
        if query is None:  # codes are language-independent
            meta = json.loads(r.content.decode("utf-8-sig"))
            codes = [v["code"] for v in meta["variables"]]
            if sorted(codes) != sorted(SELECT):
                raise SystemExit(f"unexpected dimensions {codes}")
            query = {"query": [{"code": v["code"], "selection": {"filter": "item",
                                                                  "values": SELECT[v["code"]] or v["values"]}}
                               for v in meta["variables"]],
                     "response": {"format": "json-stat2"}}
        r = call("POST", url, json=query)
        save(OUT_DIR / f"TSG11-07.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|lv}"), date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
