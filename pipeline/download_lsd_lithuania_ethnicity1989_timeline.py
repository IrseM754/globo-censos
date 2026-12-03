r"""Download the 1989 figures of Lithuania's "resident population by ethnicity" indicator (State Data Agency /
Statistics Lithuania, SDMX 2.1 web service, dataflow S3R167_M3010215_1), for the first position of the timeline
(QUESTIONS.md Q125).

The dataflow publishes the years 1989, 2001, 2011, 2021 and the recent ones (2001 onwards are
already in the project). Only 1989 is requested (`?startPeriod=1989&endPeriod=1989`). It is the only indicator of
the agency's database with a figure up to 2000 for ethnicity, language, religion, citizenship or country of birth
(the census dataflows S3R778_* start in 2001; citizenship and country of birth, S3R167_M3010216 and _M3010222,
start on 1 January 2001). Whole country only.

Licence not verified (as for the other Lithuanian sources): raw files not versioned; regenerate with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_lsd_lithuania_ethnicity1989_timeline.py
Writes data/raw/lietuva/lsd_ethnicity1989_timeline/{M3010215_1.structure.xml, S3R167_M3010215_1.data.xml, SOURCE.md}
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

API = "https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml"
FLOW, DSD, YEAR = "S3R167_M3010215_1", "M3010215_1", 1989
OUT_DIR = schema.RAW_DIR / "lietuva" / "lsd_ethnicity1989_timeline"

SOURCE_MD = """# Statistics Lithuania (State Data Agency) — resident population by ethnicity, 1989

- **API**: {api} (SDMX 2.1), dataflow `{flow}` ("Resident population at the beginning of the year by ethnicity",
  indicator S3R167), `/data/{flow}?startPeriod={year}&endPeriod={year}`, and its data structure `{dsd}`.
- **Reference year**: {year} (the period code of the observations; the dataflow publishes the years 1989,
  2001, 2011, 2021 and the recent years; its description is "Ethnicity (1979 - 2026)"). The files do not say in
  words that the 1989 figure is the census of that year, so the project labels it only by its year. Whole country.
- **Download date**: {date}
- **Licence**: not verified (as for the other Statistics Lithuania sources): figures shown citing the source; raw
  files not versioned, regenerate with `pipeline/download_lsd_lithuania_ethnicity1989_timeline.py`.
- **Files**:
{files}
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/transform_lsd_lithuania_ethnicity1989_timeline.py`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = tl.get(f"{API}/data/{FLOW}?startPeriod={YEAR}&endPeriod={YEAR}", timeout=600)
    if set(re.findall(rb'id="LAIKOTARPIS" value="([0-9]{4})"', data)) != {str(YEAR).encode()}:
        raise SystemExit(f"{FLOW}: {YEAR} not published")
    structure = tl.get(f"{API}/datastructure/LSD/{DSD}?references=children", timeout=600)
    lines = []
    for name, content in ((f"{DSD}.structure.xml", structure), (f"{FLOW}.data.xml", data)):
        (OUT_DIR / name).write_bytes(content)
        lines.append(tl.file_line(name, content))
        print(name, len(content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API, flow=FLOW, dsd=DSD, year=YEAR, date=dt.date.today().isoformat(),
                         files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
