r"""Download the 2001 and 2011 Population and Housing Census tables of Lithuania (State Data Agency / Statistics
Lithuania, SDMX 2.1 web service), for the timeline (QUESTIONS.md Q84).

Same web service, request pattern and helpers as download_lsd_lithuania.py (census 2021). The census dataflows
S3R778_* publish the 2001, 2011 and 2021 censuses in the administrative territories in force since 2000 (the 60
municipalities and 10 counties of today); only the periods 2001-2011 are requested (`?startPeriod=2001&endPeriod=2011`),
so nothing here overlaps the 2021 census source.

Dataflows:
  S3R778_GBS010302    population by territory, ethnicity, mother tongue, sex (2001, 2011)
  S3R778_GBS010503    population by ethnicity, whole country, extended list (2001, 2011)
  S3R778_GBS010306_1  population by territory, religion (2001, 2011)
  S3R778_GBS010105    population by territory, citizenship, sex (2001, 2011)
  S3R778_GBS010104    population by territory, place of birth, sex (2001, 2011)

Licence not verified (as for the 2021 census): raw files not versioned; regenerate with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_lsd_lithuania_census_timeline.py
Writes data/raw/lietuva/lsd_census_timeline/<structure>.structure.xml, <dataflow>.data.xml and SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_lsd_lithuania as base  # noqa: E402

OUT_DIR = schema.RAW_DIR / "lietuva" / "lsd_census_timeline"
PERIOD = "startPeriod=2001&endPeriod=2011"
FLOWS = {
    "S3R778_GBS010302": "GBS010302",
    "S3R778_GBS010503": "GBS010503",
    "S3R778_GBS010306_1": "GBS010306_1",
    "S3R778_GBS010105": "GBS010105",
    "S3R778_GBS010104": "GBS010104",
}

SOURCE_MD = """# Statistics Lithuania (State Data Agency) — Population and Housing Censuses 2001 and 2011

- **API**: SDMX 2.1 REST web service of the Official Statistics Portal, {api}
  (`/datastructure/LSD/<id>?references=children` = structure and codelists with Lithuanian and English names;
  `/data/<dataflow>?{period}` = SDMX-ML 2.1 generic data, periods 2001 and 2011 only).
- **Download date**: {date}
- **Reference dates**: census of 6 April 2001 (critical moment 00:00) and census of 1 March 2011.
- **Geography**: administrative territories "from 2000" (codelist SavivaldybesM1411: country, NUTS 2 regions,
  10 counties, 60 municipalities), i.e. the units in force since the 2000 reform, the same as the 2021 census.
- **Licence**: not verified (as for the 2021 census; the licence page is on the portal, not reachable from scripts).
  Figures are shown citing the source: State Data Agency (Statistics Lithuania), Population and Housing Censuses
  2001 and 2011. **Raw files not versioned**: regenerate with `pipeline/download_lsd_lithuania_census_timeline.py`.
- **Files**:
{files}
- **Use**: older census figures for the timeline (QUESTIONS.md Q84); transform:
  `pipeline/transform_lsd_lithuania_census_timeline.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for flow, dsd in FLOWS.items():
        for name, url in ((f"{dsd}.structure.xml", f"{base.API}/datastructure/LSD/{dsd}?references=children"),
                          (f"{flow}.data.xml", f"{base.API}/data/{flow}?{PERIOD}")):
            content = base.get(url)
            (OUT_DIR / name).write_bytes(content)
            lines.append(f"  - `{name}` — {url} ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
            print(name, len(content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(api=base.API, period=PERIOD, date=dt.date.today().isoformat(),
                                                        files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
