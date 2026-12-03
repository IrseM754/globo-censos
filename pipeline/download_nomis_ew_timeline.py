r"""Download the 2011 Census (England and Wales) tables on ethnic group, religion, main language and country of birth
from the Nomis API (ONS), for the timeline (QUESTIONS.md Q84).

The 2011 counterparts of the 2021 topic summaries of download_nomis_ew.py:
  KS201EW ethnic group                   NM_608_1
  KS209EW religion                       NM_616_1
  QS204EW main language (detailed)       NM_525_1
  KS204EW country of birth               NM_611_1
(KS205EW passports held is not used: people with several passports are counted under each, so it is not a partition
of the population.) Geographies: TYPE464 (local authorities: district / unitary, prior to April 2015 = the 2011
census geography), TYPE480 (regions) and TYPE499 (countries: England and Wales, England, Wales; the
published England total for the UK nation level, QUESTIONS.md Q122); rural-urban = total; value measure; columns selected to keep the files
small. OGL v3.0: raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_nomis_ew_timeline.py
Writes data/raw/uk/ons_census2021_ew_timeline/2011/<table>_<type>.csv + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_nomis_ew as base  # noqa: E402

RAW = schema.RAW_DIR / "uk" / "ons_census2021_ew_timeline"
YEAR = 2011
TABLES = {"KS201EW": ("NM_608_1", "Ethnic group"), "KS209EW": ("NM_616_1", "Religion"),
          "QS204EW": ("NM_525_1", "Main language (detailed)"), "KS204EW": ("NM_611_1", "Country of birth")}
GEOGRAPHIES = {"TYPE464": "local authorities: district / unitary (prior to April 2015)", "TYPE480": "regions",
               "TYPE499": "countries"}
SELECT = "date,geography_code,geography_name,cell_name,measures,obs_value,record_offset,record_count"

SOURCE_MD = """# ONS — 2011 Census (England and Wales): ethnic group, religion, main language, country of birth (via Nomis)

- **Page**: https://www.nomisweb.co.uk/census/2011 (2011 Census key statistics and quick statistics, Office for
  National Statistics, served by Nomis); API documentation https://www.nomisweb.co.uk/api/v01/help
- **URLs**:
{urls}
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0; Nomis marks every value "F — Free (free for publication)". Source to
  cite: Office for National Statistics, 2011 Census, via Nomis. Raw files versioned.
- **Reference date**: census day 27 March 2011 (usual residents; main language: usual residents aged 3 and over).
- **Layout**: Nomis CSV (selected columns), one row per geography × cell; `GEOGRAPHY_CODE` = ONS GSS code of the
  2011 geography; `CELL_NAME` = category as published (first = the total), `OBS_VALUE` = count.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
{files}
"""


def main() -> int:
    out = RAW / str(YEAR)
    out.mkdir(parents=True, exist_ok=True)
    urls, files = [], []
    for table, (ds, title) in TABLES.items():
        for geo, geo_name in GEOGRAPHIES.items():
            url = (f"{base.API}/{ds}.data.csv?date=latest&geography=2092957703{geo}&rural_urban=0&measures=20100"
                   f"&select={SELECT}")
            content = base.fetch_all(url)
            name = f"{table}_{geo}.csv"
            (out / name).write_bytes(content)
            urls.append(f"  - {table} {title}, {geo_name}: {url} (pages of {base.PAGE} rows, `&recordoffset=`)")
            files.append(f"  - `{YEAR}/{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
            print(name, len(content), "bytes")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(urls="\n".join(urls), date=dt.date.today().isoformat(),
                                                    files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
