"""Download Estonia's 2021 census tables (Population and Housing Census 2021, REL2021) from the
Statistics Estonia PxWeb API (andmed.stat.ee, no key).

For each table: the metadata and a JSON-stat 2 extract (every place of residence, age group = total,
sex = total, every category) in English and in Estonian. Saved as-is to
data/raw/estonia/stat_census2021/ with a SOURCE.md (SHA-256 recorded). Licence CC BY-SA 4.0 (stated
on the database pages), so the raw files are versioned.

Usage: python download_stat_estonia.py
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

API = "https://andmed.stat.ee/api/v1/{lang}/stat/{table}"
OUT_DIR = schema.RAW_DIR / "estonia" / "stat_census2021"
TABLES = {
    "RL21429": "ethnic nationality, by administrative unit",
    "RL21434": "mother tongue, by administrative unit",
    "RL21452": "religion (persons aged 15 and over), by administrative unit",
    "RL21422": "citizenship, by administrative unit",
    "RL21423": "country of birth (citizenship = total), by county",
}
# Dimensions fixed to their total (first value), identified by their code.
TOTAL_DIMS = ("Vanuserühm", "Sugu")  # age group, sex
# Extra dimensions fixed to their total in a given table.
EXTRA_TOTAL_DIMS = {"RL21423": ("Kodakondsus",)}  # citizenship
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Statistics Estonia — Population and Housing Census 2021 (REL2021)

- **API**: Statistics Estonia PxWeb, {api}; English (`en`) and Estonian (`et`).
- **Download date**: {date}
- **Licence**: Creative Commons BY-SA 4.0 — "Statistics Estonia's open data can be shared under Creative Commons (CC)
  licence BY-SA 4.0" (statement on https://andmed.stat.ee/en/stat). Source cited as: Statistics Estonia, Population
  and Housing Census 2021. Derived data from this source are shared under the same licence.
- **Reference year**: 2021 (census moment 31 December 2021).
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with
  age group = total and sex = total (RL21423: also citizenship = total); regenerate with `pipeline/download_stat_estonia.py`):
{files}
- **Variables used** (transform: `pipeline/transform_stat_estonia.py`):
  - RL21429 ethnic nationality -> `ethnicity`
  - RL21434 mother tongue -> `mother_tongue`
  - RL21452 religion, persons aged 15 and over -> `religion` (the item "Feels an affiliation to a religion" is the
    sum of the denominations listed under it and is not used; its sub-items are)
  - RL21422 citizenship (status: Estonian / Russian / another country / undetermined / unknown) -> `citizenship`
  - RL21423 country of birth (citizenship = total; county level only) -> `country_of_birth`, counties only (the
    country row is not used: Eurostat's census table already gives Estonia's country of birth at NUTS 0/3). The item
    "Foreign country" is the sum of the countries listed after it and is not used; those countries are.
- **Geography**: the place-of-residence dimension mixes levels: whole country, the 5 NUTS 3 regions (published with
  their NUTS codes EE001...EE00A), settlement-region types, the 15 counties, the 79 municipalities (14-digit codes whose
  digits 5-8 are the EHAK municipality code, e.g. `00370141000001` = Anija, EHAK 0141), and sub-municipal units. Used:
  whole country -> NUTS0 EE and NUTS2 EE00 (same territory); the NUTS 3 rows as published; the 79 municipalities ->
  GISCO LAU 2024 (`EE_<EHAK>`); the 15 counties (`00CC0000000000`) -> `EE_<EHAK county code>` on the official county
  boundaries (`data/boundaries/EHAK2017.*`, source `data/raw/estonia/ehak_counties/`; QUESTIONS.md Q10 = B).
  Each municipality's Estonian name must equal its LAU 2024 name. Four EHAK codes of the 2021 tables are not in
  LAU 2024 and are matched by their identical name: Antsla vald 0142 -> 0145, Narva-Jõesuu linn 0514 -> 0515,
  Sillamäe linn 0735 -> 0736, Valga vald 0855 -> 0857 (EHAK codes revised after 2021; the figures refer to the
  2021 territory; QUESTIONS.md Q16).
- **Published discrepancies kept as published**: in the municipal rows of RL21429/RL21434/RL21422 the categories
  differ from the published total by up to 9 persons, and each category summed over the 79 municipalities differs
  from the country figure by up to 10 (totals match exactly). RL21452 (religion) is rounded to tens and cells
  marked "." ("data too uncertain for publication") are suppressed: those regions are 'no data' for religion
  (77 of the 79 municipalities, 13 of the 15 counties and NUTS 3 EE00A; QUESTIONS.md Q16). Shares = value / sum of the published items.
"""


def query_for(meta: dict, tid: str = "") -> dict:
    fixed = TOTAL_DIMS + EXTRA_TOTAL_DIMS.get(tid, ())
    q = []
    for v in meta["variables"]:
        values = v["values"][:1] if v["code"] in fixed else v["values"]
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    return {"query": q, "response": {"format": "json-stat2"}}


def call(method: str, url: str, **kw) -> requests.Response:
    """Pace calls (PxWeb rate limit) and retry on 429."""
    for attempt in range(5):
        time.sleep(1.5)
        r = requests.request(method, url, headers=HEADERS, timeout=300, **kw)
        if r.status_code != 429:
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
    for tid in TABLES:
        for lang in ("en", "et"):
            url = API.format(lang=lang, table=tid)
            r = call("GET", url)
            save(OUT_DIR / f"{tid}.meta.{lang}.json", r.content, lines, url)
            meta = json.loads(r.content.decode("utf-8-sig"))
            r = call("POST", url, json=query_for(meta, tid))
            save(OUT_DIR / f"{tid}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|et}", table="<table>"),
                         date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
