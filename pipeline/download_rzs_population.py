r"""Download the SORS (RZS) population estimates of Serbia by NSTJ region (data.stat.gov.rs, table 18010403).

Phase 0c, F2 (QUESTIONS.md Q58.3): total population of each region from the most recent official statistic.
Eurostat demo_r_pjanaggr3 gives Serbia's NUTS regions at 1 January 2025. The Statistical Office of the Republic of
Serbia publishes in its database "Estimates of population by age and sex (beginning, middle and end of year)"
(table 18010403; indicators IND01 = population estimates on 1 January, IND03 = population estimates on 31 December)
for the Republic and the NSTJ regions (= NUTS 2024 codes RS, RS1/RS2, RS11..RS22, RS110..RS229), "since 1999 without
data for AP Kosovo and Metohija". The newest period is read from the table page (on 2026-11-28: 2025, last updated
1 Jul 2026).

The database is a web application: the page embeds the default view (Serbia only) and the data for a selection are
returned by POST /Home/DisplayResult (the same request as the page's "show" button), as an HTML fragment that
embeds the records as JSON (Indicator, Territory - NSTJ, Age, Period = <year>00, Gender, Vrednost,
IDStatusPodatka...). Only
age Total (code 0) and sex Total (code 0) are requested; the records are saved as JSON.

Writes:
  data/raw/srbija/rzs_population/18010403_<year>.json   (+ SOURCE.md)

Usage:
  .venv\Scripts\python.exe pipeline/download_rzs_population.py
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

TABLE = "18010403"
PAGE = f"https://data.stat.gov.rs/Home/Result/{TABLE}?languageCode=en-US"
POST = "https://data.stat.gov.rs/Home/DisplayResult"
INDICATORS = [f"{TABLE}IND01", f"{TABLE}IND03"]
RAW = schema.RAW_DIR / "srbija" / "rzs_population"
UA = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# SORS — Estimates of population by age and sex (beginning, middle and end of year), table {table}

- **Database page**: {page} (Statistical Office of the Republic of Serbia, data.stat.gov.rs; table last updated
  {updated}). Data requested with the page's own POST to `{post}` (indicators {indicators}, period {year},
  sex Total, age Total, all NSTJ territories listed on the page).
- **Download date**: {downloaded}
- **Licence**: SORS terms of use (https://www.stat.gov.rs/en-us/copyright/): data "may be downloaded, reproduced,
  distributed, shared, and used for commercial and non-commercial purposes (unless otherwise indicated), provided
  that any changes to the data are clearly indicated" and SORS is cited.
- **Reference date**: population estimates on 1 January {year} and on 31 December {year}. The page notes: "since
  1999 without data for AP Kosovo and Metohija".
- **Content**: one JSON record per indicator × territory (NSTJ code: RS, RS1/RS2, RS11–RS22, RS110–RS229), with
  the value (`Vrednost`) and its status flag (`IDStatusPodatka`). Used only for the total population (F2 field).
- **File**: `{file}` ({size} bytes, SHA-256 {sha}). Reproduce: `pipeline/download_rzs_population.py`; then
  `pipeline/population_rzs_serbia.py`.
"""


def records(html: str) -> list[dict]:
    m = re.search(r"pivotUI\(\s*(\[.*?\])\s*,", html, re.S)
    if not m:
        raise RuntimeError("no embedded records in the response")
    return json.loads(m.group(1))


def main() -> int:
    page = requests.get(PAGE, timeout=120, headers=UA)
    page.raise_for_status()
    periods = sorted({int(p) for p in re.findall(r'\{"id":"(\d{4})00","text":"\d{4}"', page.text)})
    territories = sorted(set(re.findall(r'\{"id":"(RS\d{0,3})","text"', page.text)))
    updated = re.search(r"Last updated on:\s*([\d/]+)", page.text)
    if not periods or "RS" not in territories or len(territories) < 30:
        raise RuntimeError(f"unexpected page: periods {periods[-3:]}, territories {territories}")
    year = periods[-1]
    query = (f"indicators={','.join(INDICATORS)}&agg-2={year}00&agg-23=0&agg-48=0&agg-102={','.join(territories)}")
    r = requests.post(POST, timeout=300, headers=UA, data={
        "languageCode": "en-US", "displayMode": "table", "subAreaId": TABLE, "uriQuery": query,
        "resultDisplayType": "1"})
    r.raise_for_status()
    recs = records(r.text)
    got = {(x["Indicator"].strip(), x["Territory - NSTJ"].strip()) for x in recs}
    if len(got) != len(recs) or len(recs) != len(INDICATORS) * len(territories):
        raise RuntimeError(f"expected {len(INDICATORS) * len(territories)} records, got {len(recs)}")
    seen = {k: {str(x[k]).strip() for x in recs} for k in ("Period", "Age", "Gender")}
    if seen != {"Period": {f"{year}00"}, "Age": {"Total"}, "Gender": {"Total"}}:
        raise RuntimeError(f"records outside the requested period, age or sex: {seen}")
    RAW.mkdir(parents=True, exist_ok=True)
    for old in RAW.glob(f"{TABLE}_*.json"):
        old.unlink()
    out = RAW / f"{TABLE}_{year}.json"
    body = json.dumps({"query": query, "updated": updated.group(1) if updated else None, "records": recs},
                      ensure_ascii=False, indent=1).encode("utf-8")
    out.write_bytes(body)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        table=TABLE, page=PAGE, post=POST, indicators=", ".join(INDICATORS), year=year,
        updated=updated.group(1) if updated else "?", downloaded=dt.date.today().isoformat(), file=out.name,
        size=len(body), sha=hashlib.sha256(body).hexdigest()), encoding="utf-8")
    print(f"{out.relative_to(schema.ROOT)}: {len(recs)} records, year {year}, {len(territories)} territories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
