r"""Download the ONS Annual Population Survey (APS) shares of UK-born / non-UK-born and UK / non-UK nationals
by local authority from Nomis (dataset NM_17_5), the newest official sub-national series on country of birth
and nationality in the United Kingdom.

Phase 0c (QUESTIONS.md Q58). Searched on 2026-11-26: ONS discontinued its APS estimates by individual country
of birth and nationality after the year to June 2021 (FOI-2025-2614); the 2024 ad hoc table 3063 is UK-wide
only (grouped countries); the admin-based country-of-birth research (10 Nov 2026) covers 2021 and is "not
official statistics". What Nomis still publishes by local authority, for rolling 12-month APS periods up to
"Jul 2025-Jun 2026", are four published categories per variable (they add up to 100 %):

  country of birth  861 white UK born · 862 white not UK born · 863 ethnic minority UK born ·
                    864 ethnic minority not UK born
  nationality       881 white UK national · 882 white not UK national · 883 ethnic minority UK national ·
                    884 ethnic minority not UK national

Measures: 20599 percentage, 21001 numerator (persons, rounded), 21002 denominator, 21003 95 % confidence
interval (percentage points). Survey estimates with sampling error: the confidence interval is kept.
Geography: TYPE424 = local authorities, district / unitary (as of April 2023) — the UKLAD2023 geometry.

Second file (QUESTIONS.md Q83 = A, 2026-11-30): ethnic group of the population aged 16 and over, six published
groups — 557 "% of white - aged 16+", 794 mixed ethnic group, 795 Indian, 796 Pakistani/Bangladeshi, 797 Black or
Black British, 798 other ethnic group ("Percentage of population aged 16+ who are ...").

Writes:
  data/raw/uk/nomis_aps_nm17/nm_17_5_birth_nationality_<period>.csv
  data/raw/uk/nomis_aps_nm17/nm_17_5_ethnicity_<period>.csv (+ SOURCE.md for both)

How (and whether) these are shown is a user decision (QUESTIONS.md Q62); this script only downloads.

Usage:
  .venv\Scripts\python.exe pipeline/download_nomis_aps_birth_nationality.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://www.nomisweb.co.uk/api/v01/dataset/NM_17_5.data.csv"
FILES = {"birth_nationality": "861,862,863,864,881,882,883,884", "ethnicity": "557,794,795,796,797,798"}
PARAMS = {
    "geography": "TYPE424",
    "date": "latest",
    "measures": "20599,21001,21002,21003",
    "select": "date_name,geography_code,geography_name,variable,variable_name,measures,measures_name,"
              "obs_value,obs_status,obs_status_name",
}
RAW = schema.RAW_DIR / "uk" / "nomis_aps_nm17"

SOURCE_MD = """# ONS Annual Population Survey via Nomis (NM_17_5): UK-born / UK-national shares by local authority

- **URL**: {url}
  (dataset page: https://www.nomisweb.co.uk/datasets/apsnew)
- **Download date**: {downloaded}
- **Licence**: Open Government Licence v3.0; source: Office for National Statistics, Annual Population Survey,
  via Nomis.
- **Reference period**: {period} (rolling 12-month APS estimate; survey with sampling error, 95 % confidence
  intervals included as the «Confidence» measure).
- **Geography**: local authorities, district / unitary as of April 2023 (Nomis TYPE424) — {n_geo} areas.
- **Variables** (published categories, adding up to 100 % within each group): 861 white UK born, 862 white not
  UK born, 863 ethnic minority UK born, 864 ethnic minority not UK born; 881 white UK national, 882 white not
  UK national, 883 ethnic minority UK national, 884 ethnic minority not UK national.
- **Ethnic group, aged 16+** (Q83 = A): 557 % of white - aged 16+, 794 mixed ethnic group, 795 Indian,
  796 Pakistani/Bangladeshi, 797 Black or Black British, 798 other ethnic group ("Percentage of population aged
  16+ who are ..."); the six add up to 100 % where none is suppressed.
- **Measures**: Variable (percentage), Numerator, Denominator (persons, rounded by ONS), Confidence.
- **Context** (what was searched, 2026-11-26): ONS stopped its APS estimates by individual country of birth and
  nationality after the year to June 2021 (FOI-2025-2614); the 2024 ad hoc table 3063 is UK-wide only; the
  admin-based country-of-birth research update (10 Nov 2026) is for 2021 and "not official statistics".
- **Files**:
{files}
- **Reproduce**: `pipeline/download_nomis_aps_birth_nationality.py`.
"""


def fetch(variables: str) -> tuple[bytes, pd.DataFrame, str]:
    r = requests.get(API, params={**PARAMS, "variable": variables}, timeout=300)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    if df.empty or df["DATE_NAME"].nunique() != 1:
        raise RuntimeError(f"unexpected response: {len(df)} rows, periods {df.get('DATE_NAME', pd.Series()).unique()}")
    return r.content, df, r.url


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    lines, periods, urls, n_geo = [], set(), [], 0
    for kind, variables in FILES.items():
        data, df, url = fetch(variables)
        period = df["DATE_NAME"].iloc[0]
        periods.add(period)
        slug = re.sub(r"[^0-9A-Za-z]+", "_", period).strip("_").lower()
        name = f"nm_17_5_{kind}_{slug}.csv"
        (RAW / name).write_bytes(data)
        lines.append(f"  - `{name}` ({len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()})")
        urls.append(url)
        n_geo = max(n_geo, df["GEOGRAPHY_CODE"].nunique())
        print(f"{name}: {len(df)} rows, {df['GEOGRAPHY_CODE'].nunique()} areas, period {period}")
    if len(periods) != 1:
        raise RuntimeError(f"files of different periods: {periods}")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        url=" and ".join(urls), downloaded=dt.date.today().isoformat(), period=periods.pop(), n_geo=n_geo,
        files=chr(10).join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
