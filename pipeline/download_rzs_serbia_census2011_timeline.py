"""Download the Serbian 2011 census tables on ethnicity, mother tongue, religion, country of birth and citizenship
by NSTJ territory (SORS / RZS dissemination database data.stat.gov.rs, no key), for the timeline (QUESTIONS.md Q84).

Database area "2011 Census" (3102), tables:
  3102010403  Population by ethnicity, age and sex         (sex Total, age Total)
  3102010401  Population by mother tongue                   (sex Total)
  3102010402  Population by religion                        (sex Total)
  3102010903  Population by (place) country of birth and citizenship (all combinations)
Each table page lists its dimensions; the script reads every category code and every NSTJ territory (RS, the
two NUTS 1 parts, the four regions and the 25 areas) from the page and requests them with the page's own POST,
in Serbian Cyrillic (the labels the census publishes). Records are saved as JSON, one file per table, with a
SOURCE.md, in data/raw/srbija/rzs_census2011_timeline/. SORS terms of use allow reuse with the source cited, so
the files are versioned.

Usage: .venv\\Scripts\\python.exe pipeline/download_rzs_serbia_census2011_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://data.stat.gov.rs/Home/Result/{table}?languageCode=sr-Cyrl"
POST = "https://data.stat.gov.rs/Home/DisplayResult"
UA = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}
OUT_DIR = schema.RAW_DIR / "srbija" / "rzs_census2011_timeline"
TERRITORY = "agg-102"
# table: (file name, {dimension: fixed code (Total)} for the dimensions not wanted in full)
TABLES = {
    "3102010403": ("ethnicity.json", {"agg-23": "0", "agg-40": "0"}),
    "3102010401": ("mother_tongue.json", {"agg-23": "0"}),
    "3102010402": ("religion.json", {"agg-23": "0"}),
    "3102010903": ("country_of_birth_citizenship.json", {}),
}

SOURCE_MD = """# SORS — 2011 Census of Population, Households and Dwellings: ethnicity, mother tongue, religion, country of birth and citizenship by NSTJ territory (timeline)

- **Publisher**: Statistical Office of the Republic of Serbia (SORS / RZS), dissemination database
  https://data.stat.gov.rs/ , area "2011 Census" (Попис 2011).
- **Tables** (page; data requested with the page's own POST to `{post}`, in Serbian Cyrillic):
{tables}
- **Download date**: {date}
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): data "may be downloaded, reproduced,
  distributed, shared, and used for commercial and non-commercial purposes (unless otherwise indicated), provided
  that any changes to the data are clearly indicated" and SORS is cited. Changes made by this project: reshaping to
  the common long format and computing shares (value / published Total).
- **Reference date**: 30 September 2011, 24:00 (census moment). The census was not conducted in AP Kosovo and
  Metohija; in Preševo and Bujanovac coverage was reduced by the boycott of most of the Albanian community (SORS
  note in the census publications).
- **Content**: one JSON record per combination (territory = NSTJ code; `Vrednost` = value; status flags kept;
  "…" = not available), plus the code lists of the page (`labels`: some records carry only the code).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform:
  `pipeline/transform_rzs_serbia_census2011_timeline.py`.
"""


def dimensions(html: str) -> tuple[dict[str, list[str]], dict[str, dict[str, str]]]:
    """({'indicators': [indicator], agg-N: [every code of the dimension's list]}, {agg-N: {code: label}})."""
    m = re.search(r"indicators=(\w+IND\d+)&", html)
    if not m:
        raise RuntimeError("no indicator on the page")
    out, labels = {"indicators": [m.group(1)]}, {}
    for agg, data in re.findall(r"\$\('#(agg-\d+)'\)\.jstree\(\{\s*'core':\s*\{\s*'data'\s*:\s*(\[.*?\])\s*,", html, re.S):
        out[agg] = [d["id"] for d in json.loads(data)]
        labels[agg] = {d["id"]: d["text"] for d in json.loads(data)}
    return out, labels


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for table, (fname, fixed) in TABLES.items():
        page = requests.get(PAGE.format(table=table), timeout=120, headers=UA)
        page.raise_for_status()
        dims, labels = dimensions(page.text)
        territories = sorted(set(re.findall(r'\{"id":"(RS\d{0,3})","text"', page.text)))
        if len(territories) != 32:
            raise RuntimeError(f"{table}: {len(territories)} NSTJ territories")
        indicator = dims.pop("indicators")[0]
        dims[TERRITORY] = territories
        for k, v in fixed.items():
            if v not in dims.get(k, []):
                raise RuntimeError(f"{table}: no code {v} in {k}")
            dims[k] = [v]
        query = "&".join([f"indicators={indicator}"] + [f"{k}={','.join(v)}" for k, v in dims.items()])
        r = requests.post(POST, timeout=300, headers=UA, data={
            "languageCode": "sr-Cyrl", "displayMode": "table", "subAreaId": table, "uriQuery": query,
            "resultDisplayType": "1"})
        r.raise_for_status()
        m = re.search(r"pivotUI\(\s*(\[.*?\])\s*,", r.text, re.S)
        if not m:
            raise RuntimeError(f"{table}: no records in the response")
        recs = json.loads(m.group(1))
        expected = 1
        for v in dims.values():
            expected *= len(v)
        if len(recs) != expected:
            raise RuntimeError(f"{table}: {len(recs)} records, expected {expected}")
        body = json.dumps({"table": table, "query": query,
                           "labels": labels | {TERRITORY: {k: labels[TERRITORY][k] for k in territories}}, "records": recs}, ensure_ascii=False,
                          indent=0).encode("utf-8")
        (OUT_DIR / fname).write_bytes(body)
        lines.append(f"  - {table}: {PAGE.format(table=table)} -> `{fname}` ({len(recs)} records, {len(body)} bytes, "
                     f"SHA-256 {hashlib.sha256(body).hexdigest()})")
        print(table, fname, len(recs), "records")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(post=POST, tables="\n".join(lines),
                                                        date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
