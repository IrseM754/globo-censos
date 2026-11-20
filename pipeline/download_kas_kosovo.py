"""Download Kosovo 2024 census tables from the ASKdata PxWeb API (Kosovo Agency of Statistics, KAS; no key).

For each table: the metadata and a JSON-stat 2 extract (every municipality incl. the KOSOVA row, both census
years 2024 and 2011, sex = total, every category) in English, Albanian and Serbian. Saved as-is to
data/raw/kosovo/kas_census2024/ with a SOURCE.md (SHA-256 recorded). Not versioned (no reuse licence found;
CLAUDE.md): regenerate with this script.

Usage: python download_kas_kosovo.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
import urllib.parse
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://askdata.rks-gov.net/api/v1/{lang}/ASKdata/Census population/"
OUT_DIR = schema.RAW_DIR / "kosovo" / "kas_census2024"
DEMO = "1_Demographic_Characteristics/"
# table id -> path under API
TABLES = {
    "census2024_05": DEMO + "census2024_05.px",  # ethnic affiliation, by municipality (enumerated)
    "census2024_63": DEMO + "census2024_63.px",  # ethnic affiliation, by municipality (with estimation)
    "census2024_10": DEMO + "census2024_10.px",  # religion, by municipality
    "census2024_22": DEMO + "census2024_22.px",  # mother tongue, by municipality
    "census2024_21": DEMO + "census2024_21.px",  # place of birth, by municipality
    "tab11census": DEMO + "tab11census.px",      # country of citizenship, by municipality
}
LANGS = ("en", "sq", "sr")
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# KAS — Population and Housing Census 2024 (Kosovo Agency of Statistics)

- **API**: ASKdata PxWeb, {api} (database "ASKdata", folder "Census population"); English (`en`), Albanian (`sq`)
  and Serbian (`sr`).
- **Download date**: {date}
- **Raw files not versioned** (no reuse licence found on ask.rks-gov.net / askdata.rks-gov.net; CLAUDE.md):
  regenerate with `pipeline/download_kas_kosovo.py`. Only aggregated figures are shown, citing KAS.
- **Licence**: not stated — to be confirmed with KAS (Phase 7 permission e-mails). Source cited as: Kosovo Agency of
  Statistics (KAS), Population and Housing Census 2024.
- **Reference year**: 2024 (census reference date 5 April 2024). The tables also carry the 2011 census, not used.
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with
  sex = total, every municipality and year; regenerate with `pipeline/download_kas_kosovo.py`):
{files}
- **Variables used** (transform: `pipeline/transform_kas_kosovo.py`):
  - census2024_05 ethnic affiliation -> `ethnicity` (enumerated population; census2024_63, "with estimation", is
    downloaded for reference and not used — see QUESTIONS.md)
  - census2024_10 religion -> `religion`
  - census2024_22 mother tongue -> `mother_tongue`
  - census2024_21 place of birth -> `place_of_birth` (finest published partition)
  - tab11census country of citizenship -> `citizenship`
- **Geography**: the tables give KOSOVA and its 38 municipalities. The KOSOVA row is used for NUTS0 XK and NUTS2 XK00
  (same territory in NUTS 2024). The 38 municipalities are drawn on the geoBoundaries ADM2 geometry
  (`data/raw/kosovo/geoboundaries_adm2/`, boundary version XKMUN2017; GISCO publishes no LAU geometry for Kosovo) and
  summed to the 7 NUTS3 regions with `data/boundaries/XKMUN2017.nuts2024.csv` (no official municipality -> NUTS3
  correspondence exists; assignment by largest area overlap, QUESTIONS.md Q18 = A).
"""


def query_for(meta: dict) -> dict:
    """All values of every dimension, except sex fixed to its 'Total' value."""
    q = []
    for v in meta["variables"]:
        values = v["values"]
        if v["text"].strip().lower() in ("sex", "gjinia"):
            values = [c for c, t in zip(v["values"], v["valueTexts"]) if t.strip().lower() == "total"]
            assert len(values) == 1, v
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    return {"query": q, "response": {"format": "json-stat2"}}


def call(method: str, url: str, **kw) -> requests.Response:
    """Pace calls (PxWeb rate limit) and retry on 429/5xx."""
    for attempt in range(5):
        time.sleep(1.5)
        r = requests.request(method, url, headers=HEADERS, timeout=300, **kw)
        if r.status_code not in (429, 500, 502, 503):
            r.raise_for_status()
            return r
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    return r


def save(path: Path, content: bytes, lines: list[str], url: str) -> None:
    path.write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
    print(path.name, len(content), "bytes")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for tid, path in TABLES.items():
        meta_en = None
        for lang in LANGS:
            url = urllib.parse.quote(API.format(lang=lang) + path, safe=":/")
            r = call("GET", url)
            save(OUT_DIR / f"{tid}.meta.{lang}.json", r.content, lines, url)
            meta = json.loads(r.content.decode("utf-8-sig"))
            meta_en = meta_en or meta
            # The query is built from the English metadata (codes are language-independent).
            r = call("POST", url, json=query_for(meta_en))
            save(OUT_DIR / f"{tid}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|sq|sr}"), date=dt.date.today().isoformat(),
                         files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
