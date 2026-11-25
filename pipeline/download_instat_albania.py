"""Download Census 2023 tables by prefecture from INSTAT Albania's PX-Web database (no key).

INSTAT's PX-Web (databaza.instat.gov.al:8083) has its JSON API disabled, so each table is fetched
the way the web form does it: GET the selection page, select every value of every variable, post
"Show table", then download the JSON-stat file of that table view in the same session. Done for the
English and the Albanian interface (same codes, labels in each language). Files are saved as-is to
data/raw/albania/instat_census2023/ with a SOURCE.md (licence unclear: the JSON files are not
versioned, see .gitignore).

Usage: python download_instat_albania.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from html.parser import HTMLParser
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://databaza.instat.gov.al:8083/pxweb/{lang}/DST/START__Census2023__{folder}/{table}/"
OUT_DIR = schema.RAW_DIR / "albania" / "instat_census2023"
# table -> (PX-Web folder, description); Census_Qark = by prefecture, Cens = Albania total.
TABLES = {
    "CENS_12": ("Census_Qark", "1.12 Resident population by ethnicity (ethnic and cultural affiliation) and sex, by prefecture"),
    "CENS_13": ("Census_Qark", "1.13 Resident population by religion and sex, by prefecture"),
    "CENS_14": ("Census_Qark", "1.14 Resident population by language usually spoken at home and sex, by prefecture"),
    "CENS_9": ("Census_Qark", "1.9 Resident population by country of birth and sex, by prefecture"),
    "CENS_5": ("Census_Qark", "1.5 Resident population by citizenship and sex, by prefecture"),
    "CE14": ("Cens", "Resident population by ethnicity and sex, Albania"),
    "CE15": ("Cens", "Resident population by religion and sex, Albania"),
    "CE16": ("Cens", "Resident population by language usually spoken at home and sex, Albania"),
    "CE11": ("Cens", "Resident population by country of birth and sex, Albania"),
    "CE5": ("Cens", "Resident population by country of citizenship and sex, Albania"),
}
LANGS = ("en", "sq")
SHOW_TABLE = "ctl00$ContentPlaceHolderMain$VariableSelector1$VariableSelector1$ButtonViewTable"

SOURCE_MD = """# INSTAT — Population and Housing Census 2023, tables by prefecture (Institute of Statistics, Albania)

- **Database**: INSTAT PX-Web, Census 2023 → Census by prefecture (folder `Census_Qark`) and Census (folder `Cens`, Albania):
  {base}
  (the PX-Web JSON API is disabled; the tables are downloaded through the web form, all values selected,
  as JSON-stat: `pipeline/download_instat_albania.py`)
- **Download date**: {date}
- **Licence**: not clear. A 2026 INSTAT answer to a user request ({docx}; see also the dissemination
  policy guideline, {terms}) says its statistics may be used and shared free of charge with the source cited
  ("Source: INSTAT – Institute of Statistics, <title>, <year>"), but several INSTAT publications
  carry a notice requiring prior written permission for reproduction. Shown citing the source;
  **raw files not versioned** (CLAUDE.md; regenerate with `pipeline/download_instat_albania.py`);
  permission to be requested before launch (Phase 7). Source: INSTAT, Population and Housing Census 2023.
- **Reference year**: 2023 (census reference date 15 September 2023; results published 2024).
  Ethnicity, religion and language were voluntary questions; the published tables include the
  categories for no answer / not available. Country of birth and citizenship are published for a short
  list of countries plus "Other country" (and "Stateless" for citizenship).
- **Tables**:
{tables}
- **Geography**: Albania and its 12 prefectures (qarqe) = NUTS 3 (NUTS2024 AL011–AL035); country = NUTS 0 (AL).
- **Files**: `<table>.<lang>.json` (JSON-stat, `en` English labels, `sq` Albanian labels; same codes).
- **Use**: `pipeline/transform_instat_albania.py` -> `data/processed/shqiperia_instat_census2023.csv`
  (sex = Total; `category` = Albanian label, English label in the `.labels_en.json` sidecar).
"""


class Form(HTMLParser):
    """Collects hidden/text inputs and the options of every <select> of a PX-Web selection page."""

    def __init__(self) -> None:
        super().__init__()
        self.inputs: dict[str, str] = {}
        self.selects: dict[str, list[str]] = {}
        self._cur: str | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("name") and a.get("type") in ("hidden", "text", None):
            self.inputs[a["name"]] = a.get("value") or ""
        elif tag == "select":
            self._cur = a.get("name")
            self.selects[self._cur] = []
        elif tag == "option" and self._cur:
            self.selects[self._cur].append(a.get("value"))

    def handle_endtag(self, tag):
        if tag == "select":
            self._cur = None


def fetch(folder: str, table: str, lang: str) -> bytes:
    url = BASE.format(lang=lang, folder=folder, table=table)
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
    for table, (folder, desc) in TABLES.items():
        for lang in LANGS:
            content = fetch(folder, table, lang)
            out = OUT_DIR / f"{table}.{lang}.json"
            out.write_bytes(content)
            sha = hashlib.sha256(content).hexdigest()
            lines.append(f"  - `{table}.{lang}.json`: {desc} ({len(content)} bytes, SHA-256 {sha})")
            print(out, len(content), "bytes")
            time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(base=BASE.format(lang="en", folder="<folder>", table="<table>"), date=dt.date.today().isoformat(),
                         docx="https://www.instat.gov.al/media/iamnky2f/pergjigjet-prill-2026.docx",
                         terms="https://www.instat.gov.al/media/nvfpwhqj/dissemination-policy-guideline.pdf",
                         tables="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
