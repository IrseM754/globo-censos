r"""Total population of Gibraltar (Census of Gibraltar 2022) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Gibraltar
is drawn as one unit (GIADM2021, QUESTIONS.md Q43 = A).

Newest official figure (checked 2026-11-27): HM Government of Gibraltar publishes no population estimate after the
2022 census. The Abstract of Statistics stops at 2016, the yearly "statistics topic areas" (2025, 2026) have no
population topic, the National Income report of 26 Oct 2026 gives GDP per capita but no population, and the
"Gibraltar key indicators" page (Statistics Office, November 2026) shows "Population 37,936" = the census count.
So the figure is the usually-resident population on census day, read from the census report's sentence "On Census
Day, 14 November 2022 the usually-resident population of Gibraltar was recorded as <n>" (pdftotext, the report
already downloaded by download_gibraltar_census2022.py, source `gibraltar/census2022`) and, online, cross-checked
against the "Population" row of the key indicators page (both must agree).

Writes:
  data/processed/population/gibraltar_census2022_population.csv
      region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/transform_gibraltar_population.py [--offline]
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_gibraltar_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

SOURCE_ID = "gibraltar/census2022"
PDF = schema.RAW_DIR / "gibraltar" / "census2022" / "Census_of_Gibraltar_2022_Report.pdf"
KEY_INDICATORS = "https://www.gibraltar.gov.gi/statistics/key-indicators"
HEADERS = {"User-Agent": "census-globe-pipeline"}
OUT = schema.PROCESSED_DIR / "population" / "gibraltar_census2022_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
NUM = r"(\d{1,3}(?:,\d{3})*)"
REPORT_RX = re.compile(r"On\s+Census\s+Day,\s+\d{1,2}\s+November\s+(\d{4})\s+the\s+usually-resident\s+population\s+"
                       r"of\s+Gibraltar\s+was\s+recorded\s+as\s+" + NUM)
PAGE_RX = re.compile(r"Population\s+" + NUM + r"\s+Currency")


def number(s: str) -> int:
    return int(re.sub(r"\D", "", s))


def pdf_text(pdf: Path) -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True)
    return res.stdout.decode("utf-8")


def page_text(raw: str) -> str:
    raw = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def from_report(text: str) -> tuple[int, int]:
    m = REPORT_RX.search(re.sub(r"\s+", " ", text))
    if not m:
        raise SystemExit("sentence 'On Census Day, ... the usually-resident population of Gibraltar was recorded as "
                         "<n>' not found")
    return int(m.group(1)), number(m.group(2))


def from_page(text: str) -> int | None:
    m = PAGE_RX.search(text)
    return number(m.group(1)) if m else None


def frame(year: int, total: int) -> pd.DataFrame:
    return pd.DataFrame([{"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                          "year": year, "population": total, "source_id": SOURCE_ID}])[POP_COLUMNS]


def main(argv: list[str]) -> int:
    if not PDF.exists():
        print(f"Missing {PDF}; run pipeline/download_gibraltar_census2022.py first")
        return 1
    year, total = from_report(pdf_text(PDF))
    if "--offline" not in argv:
        r = requests.get(KEY_INDICATORS, headers=HEADERS, timeout=120)
        r.raise_for_status()
        shown = from_page(page_text(r.text))
        if shown != total:
            raise SystemExit(f"census report says {total}, key indicators page shows {shown}: a newer figure may "
                             "be out; find its source before updating")
    df = frame(year, total)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: Gibraltar census {year}, {total} usually-resident population")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
