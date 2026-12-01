"""Download the Hungarian censuses of 2011 and 2001 by settlement from the KSH census database API, for the timeline
(QUESTIONS.md Q84).

The census database of the 2022 census (download_ksh_hungary.py) also holds the 2011 and 2001 censuses in the same
dataflow (WBS003 "Population data by settlement", codelist CL_TIME_PERIOD = 2022, 2011, 2001), with the same items
and territories. This script saves, as-is, the structure and one observation file per variable group and year:
VALLAS_V1 (religion), EG (nationality / ethnic group), MT (mother tongue), FMF (language spoken with family members
or friends), the group code being the total population.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ksh_hungary_timeline.py
Writes data/raw/magyarorszag/ksh_census2022_timeline/{structure_WBS003.json, WBS003_<group>_<year>.json, SOURCE.md}.
Licence CC BY 4.0 (as the 2022 files); the JSON files are large and not versioned (.gitignore).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_ksh_hungary as base  # noqa: E402

OUT_DIR = schema.RAW_DIR / "magyarorszag" / "ksh_census2022_timeline"
YEARS = ["2011", "2001"]

SOURCE_MD = """# KSH — Population Censuses 2011 and 2001 by settlement, from the census database of the 2022 census (timeline)

- **Page**: https://nepszamlalas2022.ksh.hu/adatbazis/ (dataflow {dataflow} "A népesség adatai településenként" /
  "Population data by settlement", periods 2011 and 2001); same JSON API as `../ksh_census2022/SOURCE.md`.
- **API version**: {version}
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: {licence}. Raw files **not versioned** because of their size; regenerate with
  `pipeline/download_ksh_hungary_timeline.py`.
- **Reference dates**: 1 October 2011 and 1 February 2001 (census days).
- **Layout**: as the 2022 files (structure message with the territories and items in Hungarian and English; one list
  of observations per variable group and year).
- **Use**: older figures for the timeline (QUESTIONS.md Q84). Transform: `pipeline/transform_ksh_hungary_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    version = json.loads(base.get(f"{base.API}/version"))["version"]
    structure = base.get(f"{base.API}/structure/{base.DATAFLOW}/{version}")
    codelists = {cl["id"]: cl["codes"] for cl in json.loads(structure)["data"]["codelists"]}
    periods = [c["id"] for c in codelists["CL_TIME_PERIOD"]]
    if not set(YEARS) <= set(periods):
        raise ValueError(f"periods {periods}")
    items = codelists["CL_TEL_SZ_ADAT"]
    downloads = [(f"structure_{base.DATAFLOW}.json", None)]
    for year in YEARS:
        for group in base.GROUPS:
            codes = [group] + [c["id"] for c in items if c.get("parent") == group
                               or any(p["id"] == c.get("parent") and p.get("parent") == group for p in items)]
            downloads.append((f"{base.DATAFLOW}_{group}_{year}.json",
                              f"{base.API}/dataflows/{base.DATAFLOW}/{version}/d/TIME_PERIOD:{year},TERUL_GEO5,"
                              f"TEL_SZ_ADAT:{'+'.join(codes)}"))
    urls, files = [], []
    for name, url in downloads:
        content = structure if url is None else base.get(url)
        if not content.lstrip().startswith((b"{", b"[")):
            raise ValueError(f"{url}: not JSON")
        (OUT_DIR / name).write_bytes(content)
        if url:
            urls.append(f"  - {url}")
        files.append(f"  - `{name}` ({len(content)} bytes) — {hashlib.sha256(content).hexdigest()}")
        print(name, len(content), "bytes")
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(dataflow=base.DATAFLOW, version=version, urls="\n".join(urls),
                         date=dt.date.today().isoformat(), licence=base.LICENCE, files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
