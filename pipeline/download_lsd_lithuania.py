"""Download Lithuania's 2021 Population and Housing Census tables (State Data Agency / Statistics Lithuania,
Official Statistics Portal) through its public SDMX 2.1 REST API (no key).

The portal itself (osp.stat.gov.lt) answers Cloudflare 403 to scripts, but the SDMX web service
(osp-rs.stat.gov.lt) is open. For each dataflow: the data structure with its codelists (Lithuanian and English
names; `?references=children`) and the data (SDMX-ML 2.1 generic, every dimension item). Saved as-is to
data/raw/lietuva/lsd_census2021/ with a SOURCE.md (SHA-256 recorded). Licence not verified (the licence page is
on the blocked portal): raw files not versioned (CLAUDE.md); regenerate with this script.

Usage: python download_lsd_lithuania.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://osp-rs.stat.gov.lt/ords/ipospp/ospp/rest_xml"
OUT_DIR = schema.RAW_DIR / "lietuva" / "lsd_census2021"
# dataflow -> data structure id
FLOWS = {
    "S3R778_GBS010301": "GBS010301",      # population by administrative territory, age, ethnicity, sex (2021)
    "S3R778_GBS010503": "GBS010503",      # population by ethnicity, country (2001, 2011, 2021)
    "S3R778_GBS010509": "GBS010509",      # population by administrative territory, mother tongue (2021)
    "S3R778_GBS010306_1": "GBS010306_1",  # population by administrative territory, religion (2001-2021)
}
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# Statistics Lithuania (State Data Agency) — Population and Housing Census 2021

- **API**: SDMX 2.1 REST web service of the Official Statistics Portal, {api} (`/datastructure/LSD/<id>?references=children`
  = structure and codelists with Lithuanian and English names; `/data/<dataflow>` = SDMX-ML 2.1 generic data).
  The portal pages (osp.stat.gov.lt) answer Cloudflare 403 to scripts; the web service is open.
- **Download date**: {date}
- **Reference date**: census of 1 January 2021 (register-based census).
- **Licence**: not verified — the licence/terms page is on the portal, which is not reachable from scripts.
  Figures are shown citing the source: State Data Agency (Statistics Lithuania), Population and Housing Census 2021.
  **Raw files not versioned** (CLAUDE.md): regenerate with `pipeline/download_lsd_lithuania.py`.
- **Files**:
{files}
- **Variables used** (transform: `pipeline/transform_lsd_lithuania.py`; year 2021 only):
  - S3R778_GBS010301 ethnicity (6 named ethnicities, "Other", "Not indicated") by administrative territory, age group
    and sex -> `ethnicity`: sex = total, summed over the 19 age groups (the table has no age total).
  - S3R778_GBS010503 ethnicity, country only, extended nomenclature (58 named ethnicities, "Other", "Not indicated")
    -> `ethnicity` for the country (finest published partition, as for Bulgaria).
  - S3R778_GBS010509 mother tongue (8 languages, "Two mother tongues", "Other") -> `mother_tongue`.
  - S3R778_GBS010306_1 religion (15 religious communities, "Not any", "Not indicated", "Other") -> `religion`.
  Cells flagged `konfidencialus` (confidential data) -> residual "Not published (confidential)" = published total
  minus the published categories (QUESTIONS.md Q16 = B); `nebuvo` (category not applicable) = 0.
- **Geography**: territory codes of codelist SavivaldybesM1411: `00` Republic of Lithuania -> NUTS0 LT (and NUTS1 LT0
  is not in the catalogue), `LT01`/`LT02` -> NUTS2, counties `01`-`10` -> NUTS3 (by name, checked against the
  official LAU 2024 -> NUTS 2024 correspondence of their municipalities), the 60 municipalities -> GISCO LAU 2024
  `LT_<code>` (same codes; names checked).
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


def save(name: str, url: str, lines: list[str]) -> None:
    content = get(url)
    (OUT_DIR / name).write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    lines.append(f"  - `{name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
    print(name, len(content), "bytes")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for flow, dsd in FLOWS.items():
        save(f"{dsd}.structure.xml", f"{API}/datastructure/LSD/{dsd}?references=children", lines)
        save(f"{flow}.data.xml", f"{API}/data/{flow}", lines)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API, date=dt.date.today().isoformat(), files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
