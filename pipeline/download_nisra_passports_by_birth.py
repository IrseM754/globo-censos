"""Download NISRA Census 2021 table DT-0021 "Country of Birth (12 Categories) by Passports Held (18 Categories)".

Why: in the non-native view of the Northern Ireland "Passports held" mode, an Irish passport counts as national only
for people born in Northern Ireland (QUESTIONS.md Q31: people born there may hold British, Irish or both passports
under the Good Friday Agreement, but an Irish passport held by someone born elsewhere is not native). This
ready-made table of the NISRA Flexible Table Builder crosses both variables by Local Government District, so the
native part of each Irish-passport category can be read from published counts (colouring only; nothing is
estimated). See pipeline/build_native_fractions.py.

Saves, as-is, to data/raw/uk/nisra_dt0021/:
  dt0021_lgd14.csv   Local Government District 2014 (11 LGDs x 12 x 18 = 2,376 counts)
  dt0021_ni.csv      Northern Ireland as a whole (12 x 18 counts), for the ITL1 region TLN
and a SOURCE.md (SHA-256 recorded). Both files are small and versioned (Open Government Licence v3.0).

Usage: python download_nisra_passports_by_birth.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://build.nisra.gov.uk/en/custom/table.csv?d=PEOPLE"
VARS = "&v=COB_BASIC&v=PASSPORTS_HELD_AGG18"
FILES = {
    "dt0021_lgd14.csv": BASE + "&v=LGD14" + VARS,
    "dt0021_ni.csv": BASE + VARS,
}
PAGE = "https://build.nisra.gov.uk/en/standard/DT-0021"
OUT_DIR = schema.RAW_DIR / "uk" / "nisra_dt0021"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# NISRA Census 2021 — DT-0021 Country of Birth (12 Categories) by Passports Held (18 Categories)

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), Census 2021, Flexible Table Builder,
  ready-made table DT-0021 ({page}).
- **Population**: usual residents of Northern Ireland, census day 21 March 2021.
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (https://www.nisra.gov.uk/crown-copyright). Attribution:
  "Source: NISRA, Census 2021".
- **Note**: the Flexible Table Builder applies NISRA's statistical disclosure control, so these counts can differ
  slightly from the Main Statistics tables; only ratios within this table are used.
- **Use**: colouring only — share of each Irish-passport category held by people born in Northern Ireland, per
  LGD and for Northern Ireland (QUESTIONS.md Q31). `pipeline/build_native_fractions.py` ->
  `web/src/generated/native_fractions.json`.
- **Files** (versioned; regenerate with `pipeline/download_nisra_passports_by_birth.py`):
{files}
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, url in FILES.items():
        r = requests.get(url, headers=HEADERS, timeout=120)
        r.raise_for_status()
        if not r.content.startswith(b"Local Government District 2014 Code" if "lgd14" in name else b"Country of Birth"):
            raise ValueError(f"{name}: unexpected header {r.content[:80]!r}")
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{name}` — {url} ({len(r.content)} bytes, SHA-256 {sha})")
        print(OUT_DIR / name, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(page=PAGE, date=dt.date.today().isoformat(), files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
