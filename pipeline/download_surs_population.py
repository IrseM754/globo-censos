"""Download Slovenia's half-yearly population by municipality (SiStat table 05C4004S, latest half-year, Central
Population Register) from the SURS PxWeb API (pxweb.stat.si, no key), for the F2 total-population field.

Phase 0c, F2 (QUESTIONS.md Q58.3): the total population of each region, from the most recent official population
statistic. Only the latest half-year is kept (H1 = 1 January, H2 = 1 July, table note); sex = total, age = total,
Slovenia and every municipality. Metadata and a JSON-stat 2 extract in English and in Slovenian are saved as-is to
data/raw/eslovenia/surs_population/ with a SOURCE.md (SHA-256 recorded). Licence CC BY 4.0 (as for the other SURS
tables, download_surs.py), so the raw files are versioned (a few KB).

Usage: python download_surs_population.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import download_surs_register as reg  # noqa: E402  (same API, pacing and saving helpers)
import schema  # noqa: E402

OUT_DIR = schema.RAW_DIR / "eslovenia" / "surs_population"
TABLE = "05C4004S"
PERIOD_DIM = "POLLETJE"
TOTAL_DIMS = ("SPOL", "STAROST")  # first value = total

SOURCE_MD = """# SURS — population by municipality, {period} (SiStat 05C4004S)

- **Table**: 05C4004S "Population by large and 5-year age groups and sex, municipalities, Slovenia, half-yearly"
  (Slovenian: "Prebivalstvo po velikih in petletnih starostnih skupinah in spolu, občine, Slovenija, polletno").
- **API**: SURS SiStat PxWeb v1, {api}; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2).
- **Download date**: {date}
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference date**: half-year {period} (table note: "H1 as of 1. 1., H2 as of 1. 7."), i.e. {refdate}; population
  statistics of SURS based on the Central Population Register (statistical definition of population since 2008).
- **Extract**: latest half-year only, sex = "Sex - TOTAL", age = "Age - TOTAL", Slovenia and all municipalities
  (codes = the SURS municipality codes, the same as GISCO LAU 2024 `SI_<code>`).
- **Files** (versioned; regenerate with `pipeline/download_surs_population.py`):
{files}
- **Used for** (`pipeline/population_surs_slovenia.py`): total population of Slovenia (NUTS 0) and of each
  municipality (LAU 2024), shown in the tooltip and panel (Phase 0c F2), never mixed with the map shares.
"""


def query_for(meta: dict) -> tuple[dict, str]:
    q, period = [], ""
    for v in meta["variables"]:
        if v["code"] == PERIOD_DIM:
            period = v["values"][-1]
            values = [period]
        elif v["code"] in TOTAL_DIMS:
            values = v["values"][:1]
        else:
            values = v["values"]
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    if not period:
        raise ValueError("no half-year dimension")
    return {"query": q, "response": {"format": "json-stat2"}}, period


def reference_date(period: str) -> str:
    """'2026H2' -> '1 July 2026' (table note: H1 as of 1 January, H2 as of 1 July)."""
    year, half = period.split("H")
    return f"1 {'January' if half == '1' else 'July'} {year}"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    periods = set()
    for lang in ("en", "sl"):
        url = reg.API.format(lang=lang, table=TABLE)
        r = reg.call("GET", url)
        reg.save(OUT_DIR / f"{TABLE}.meta.{lang}.json", r.content, lines, url)
        query, period = query_for(json.loads(r.content.decode("utf-8-sig")))
        periods.add(period)
        r = reg.call("POST", url, json=query)
        reg.save(OUT_DIR / f"{TABLE}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    if len(periods) != 1:
        raise ValueError(f"en and sl metadata give different latest half-years: {periods}")
    period = periods.pop()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=reg.API.format(lang="{en|sl}", table=TABLE), period=period,
                         refdate=reference_date(period), date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
