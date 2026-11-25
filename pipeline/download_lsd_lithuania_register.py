"""Download Lithuania's annual population statistics (resident population at the beginning of the year, from the
population register) by ethnicity, citizenship and country of birth, through the public SDMX 2.1 REST API of the
Official Statistics Portal (State Data Agency / Statistics Lithuania; no key).

Newer than the 2021 census (QUESTIONS.md Q48: the newest official figure wins where it is published). These tables
are published for the whole country only (no territorial dimension). For each dataflow: the data structure with its
codelists (Lithuanian and English names) and the data from the previous year on (`?startPeriod=`; the full series
with every age group is ~200 MB per table); the transform keeps the latest year. Saved as-is to
data/raw/lietuva/lsd_register/ with a SOURCE.md (SHA-256 recorded). Licence not verified (the licence page is on the
portal, which answers Cloudflare 403 to scripts): raw files not versioned (CLAUDE.md), as for the 2021 census;
regenerate with this script.

Usage: python download_lsd_lithuania_register.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml"
OUT_DIR = schema.RAW_DIR / "lietuva" / "lsd_register"
# dataflow -> data structure id
FLOWS = {
    "S3R167_M3010215_1": "M3010215_1",  # resident population at the beginning of the year by ethnicity
    "S3R167_M3010216": "M3010216",      # ... by citizenship, age group, sex (and Human Development Index group)
    "S3R167_M3010222": "M3010222",      # ... by country of birth, age group, sex (and Human Development Index group)
}
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Statistics Lithuania (State Data Agency) — resident population at the beginning of the year (population register)

- **API**: SDMX 2.1 REST web service of the Official Statistics Portal, {api} (`/datastructure/LSD/<id>?references=children`
  = structure and codelists with Lithuanian and English names; `/data/<dataflow>?startPeriod={start}` = SDMX-ML 2.1
  generic data from {start} on). The portal pages (osp.stat.gov.lt) answer Cloudflare 403 to scripts; the web
  service is open.
- **Download date**: {date}
- **Dataflows** (indicator S3R167 "Resident population at the beginning of the year", annual population statistics
  of Statistics Lithuania based on the Population Register):
  - S3R167_M3010215_1 by ethnicity (10 named ethnicities, "Other ethnicities", "Not indicated").
  - S3R167_M3010216 by citizenship (35 countries, "Other countries", "Stateless", "Population with more than one
    citizenship", "Unknown"), age group and sex.
  - S3R167_M3010222 by country of birth (47 countries, "Other countries", "Unknown"), age group and sex.
  Whole country only (the tables have no administrative-unit dimension: `DS_REGIONAL` = N).
- **Reference date**: 1 January {year} (latest year in the data). Shown as "population register, 1 Jan <year>"
  (QUESTIONS.md Q11, Q48), never as a census.
- **Licence**: not verified — the licence/terms page is on the portal, which is not reachable from scripts.
  Figures are shown citing the source: State Data Agency (Statistics Lithuania), Official Statistics Portal.
  **Raw files not versioned** (CLAUDE.md): regenerate with `pipeline/download_lsd_lithuania_register.py`.
- **Files**:
{files}
- **Variables used** (transform: `pipeline/transform_lsd_lithuania_register.py`; latest year; sex = total, age =
  total, Human Development Index group = total): ethnicity -> `ethnicity`, citizenship -> `citizenship_country`,
  country of birth -> `country_of_birth`, for NUTS 0 LT. Cells flagged `konfidencialus` (confidential) -> residual
  "Not published (confidential)" = published total minus the published categories (QUESTIONS.md Q16 = B);
  `nebuvo` (category not applicable) = 0.
"""


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=600)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))
    raise RuntimeError("unreachable")


def save(name: str, url: str, lines: list[str]) -> bytes:
    content = get(url)
    (OUT_DIR / name).write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    lines.append(f"  - `{name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
    print(name, len(content), "bytes")
    return content


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    start = dt.date.today().year - 1
    lines: list[str] = []
    years = []
    for flow, dsd in FLOWS.items():
        save(f"{dsd}.structure.xml", f"{API}/datastructure/LSD/{dsd}?references=children", lines)
        data = save(f"{flow}.data.xml", f"{API}/data/{flow}?startPeriod={start}", lines)
        years.append(max(int(y) for y in re.findall(rb'id="LAIKOTARPIS" value="([0-9]{4})"', data)))
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API, start=start, year=min(years), date=dt.date.today().isoformat(),
                         files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
