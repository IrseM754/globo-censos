r"""Download the total population of Jersey (Statistics Jersey, yearly population estimate) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Jersey is
outside NUTS and drawn as one unit (JENE511 `JE`).

Source: Statistics Jersey's yearly report "Population and migration <year>: total population" (stats.je), which
gives the population at the end of the year, estimated from linked administrative data and rounded to tens. The
newest report is found by searching the stats.je publication list; the figure is read from the report's sentence
"The population at the end of <year> is provisionally estimated to be <n>" and cross-checked against the main
points sentence "The population at the end of <year> was <n>" (both must agree). The estimate for the latest year
is provisional (revised in the next year's report); the tooltip says so.

Licence: Creative Commons Attribution 4.0 International (https://stats.je/copyright-and-disclaimer/), attribution
to Statistics Jersey. The report page (HTML, ~175 KB) is versioned.

Writes:
  data/raw/jersey/statsjersey_population/population_and_migration_<year>_total_population.html + SOURCE.md
  data/processed/population/jersey_statsjersey_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_statsjersey_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import re
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_jersey_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

SOURCE_ID = "jersey/statsjersey_population"
SEARCH = "https://stats.je/publications/?search_query=population+and+migration+total+population"
LINK = re.compile(r'href="(https://stats\.je/publication/population-and-migration-(\d{4})-total-population/)')
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "jersey" / "statsjersey_population"
OUT = schema.PROCESSED_DIR / "population" / "jersey_statsjersey_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
NUM = r"(\d{1,3}(?:,\d{3})+)"
ESTIMATE_RX = re.compile(r"The population at the end of (\d{4}) is provisionally estimated to be " + NUM)
POINT_RX = re.compile(r"The population at the end of (\d{4}) was " + NUM)
PUBLISHED_RX = re.compile(r'"datePublished":"(\d{4}-\d{2}-\d{2})')

SOURCE_MD = """# Statistics Jersey — total population, end of {year} (provisional estimate)

- **Publisher**: Statistics Jersey (Government of Jersey).
- **Page**: {url} — report "Population and migration {year}: total population", published {published}
  (found through the stats.je publication list: {search}).
- **File**: `{name}` — the report page as served ({size} bytes, SHA-256 {sha}).
- **Reference date**: end of {year} (31 December {year}); report: "The population at the end of {year} is
  provisionally estimated to be {total_txt}". Estimated from linked administrative data, rounded to tens;
  provisional until the next year's report revises it.
- **Download date**: {date}
- **Licence**: Creative Commons Attribution 4.0 International (https://stats.je/copyright-and-disclaimer/);
  attribution to Statistics Jersey. File versioned.
- **Variable**: total resident population of Jersey = {total}. Shown as the total population in the tooltip and
  panel (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the shares of the map modes.
- **Geography**: the whole island as one unit (JENE511 `JE`).
- **Reproduce**: `pipeline/download_statsjersey_population.py` →
  `data/processed/population/jersey_statsjersey_population.csv`.
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    return r.content


def page_text(raw: str) -> str:
    raw = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def number(s: str) -> int:
    return int(s.replace(",", ""))


def parse(raw: str) -> tuple[int, int]:
    """(year, population) from the report page; the estimate sentence and the main point must agree."""
    text = page_text(raw)
    est = ESTIMATE_RX.search(text)
    if not est:
        raise SystemExit("sentence 'The population at the end of <year> is provisionally estimated to be <n>' not found")
    year, total = int(est.group(1)), number(est.group(2))
    points = {(int(m.group(1)), number(m.group(2))) for m in POINT_RX.finditer(text)}
    if (year, total) not in points:
        raise SystemExit(f"estimate {year}: {total} not repeated in the main points {sorted(points)}")
    return year, total


def frame(year: int, total: int) -> pd.DataFrame:
    return pd.DataFrame([{"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                          "year": year, "population": total, "source_id": SOURCE_ID}])[POP_COLUMNS]


def download() -> Path:
    links = {(m.group(1), m.group(2)) for m in LINK.finditer(get(SEARCH).decode("utf-8", "replace"))}
    if not links:
        raise SystemExit(f"no 'Population and migration <year>: total population' report in {SEARCH}")
    url, year = max(links, key=lambda x: x[1])
    content = get(url)
    raw = content.decode("utf-8", "replace")
    y, total = parse(raw)
    if str(y) != year:
        raise SystemExit(f"report {year} gives the population at the end of {y}")
    published = PUBLISHED_RX.search(raw)
    RAW.mkdir(parents=True, exist_ok=True)
    for old in RAW.glob("*.html"):
        old.unlink()
    path = RAW / f"population_and_migration_{year}_total_population.html"
    path.write_bytes(content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=y, url=url, search=SEARCH, published=published.group(1) if published else "(date not found)",
        name=path.name, size=len(content), sha=hashlib.sha256(content).hexdigest(), total_txt=f"{total:,}",
        total=total, date=dt.date.today().isoformat()), encoding="utf-8")
    return path


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        files = sorted(RAW.glob("population_and_migration_*_total_population.html"))
        if not files:
            print(f"Missing report in {RAW}; run without --offline")
            return 1
        path = files[-1]
    else:
        path = download()
    df = frame(*parse(path.read_text(encoding="utf-8", errors="replace")))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: Jersey end of {df['year'].iloc[0]}, {df['population'].iloc[0]} residents")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
