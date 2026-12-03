r"""Download older years of the Netherlands' population by nationality at 1 January (CBS StatLine 85644NED), for the
timeline (QUESTIONS.md Q84).

Same table, dimensions and selection as download_cbs_netherlands.py (both sexes, all ages), for the years of
config/timeline.yaml that the table publishes (it starts in 2014), restricted to the Netherlands (NL01) and the 12
provinces (PV20-PV31): municipalities are merged and their borders corrected almost every year without a
machine-readable list of changes, so only the provinces (unchanged since Flevoland, 1986) are used for older years.
The country-of-birth table (85458NED) starts in 2022 and has no older years.

Usage:  .venv\Scripts\python.exe pipeline/download_cbs_netherlands_timeline.py
Writes data/raw/nederland/cbs_statline_timeline/85644NED.<year>.data.json + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_cbs_netherlands as base  # noqa: E402

OUT = schema.RAW_DIR / "nederland" / "cbs_statline_timeline"
TABLE = "85644NED"
REGIONS = ["NL01"] + [f"PV{i}" for i in range(20, 32)]

SOURCE_MD = """# CBS StatLine — 85644NED, older years (Netherlands and provinces)

- **Table**: 85644NED — Bevolking; geslacht, leeftijd, nationaliteit en regio, 1 januari
  (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/85644NED/table)
- **API**: {feed}/85644NED/TypedDataSet (OData, no key)
- **Selection**: Geslacht = {sex} (men and women), Leeftijd = {age} (all ages), Perioden = {periods};
  RegioS = NL01 (Nederland) and PV20-PV31 (the 12 provinces).
- **Download date**: {today}
- **Licence**: CBS, CC BY 4.0 (as `../cbs_statline/SOURCE.md`). Raw files versioned.
- **Reference dates**: population on 1 January of each year, municipal population registers (BRP).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Category codes and labels: `../cbs_statline/`.
  Since Q112.2 transform_cbs_netherlands_timeline.py keeps only the regions and years that
  `../cbs_statline_older_timeline/` (84727NED, every municipality) does not cover (currently Groningen and
  Friesland, 2016).
- **Files** (SHA-256):
{files}
"""


def observations(period: str) -> list[dict]:
    regions = " or ".join(f"RegioS eq '{r.ljust(6)}'" for r in REGIONS)
    flt = (f"Perioden eq '{period}' and Geslacht eq '{base.TOTAL_SEX}' and Leeftijd eq '{base.TOTAL_AGE}' "
           f"and ({regions})")
    url, params, rows = f"{base.FEED}/{TABLE}/TypedDataSet", {"$format": "json", "$filter": flt}, []
    while url:
        page = base.get(url, params)
        rows += page["value"]
        url, params = page.get("odata.nextLink"), None
    return rows


def main() -> int:
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["years"]
    published = {p["Key"] for p in base.dimension(TABLE, "Perioden")}
    OUT.mkdir(parents=True, exist_ok=True)
    files, periods = [], []
    for y in years:
        period = f"{y}JJ00"
        if period not in published:
            print(y, "not published")
            continue
        rows = observations(period)
        regs = {r["RegioS"].strip() for r in rows}
        if regs != set(REGIONS):
            raise ValueError(f"{y}: regions {sorted(regs)}")
        path = OUT / f"{TABLE}.{y}.data.json"
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
        files.append(f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}")
        periods.append(period)
        print(y, len(rows), "observations")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(feed=base.FEED, sex=base.TOTAL_SEX, age=base.TOTAL_AGE,
                                                    periods=", ".join(periods), today=date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
