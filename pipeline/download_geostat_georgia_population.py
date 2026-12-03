r"""Download the population of Georgia's regions and self-governed units on 1 January (Geostat) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Georgia is
outside NUTS, so Eurostat gives no regional figure; Geostat publishes the population as of 1 January by region and
self-governed unit (estimate based on the 2024 census plus natural and migration movement).

Workbook "Population as of 1 January by regions and self-governed units" (in thousands, three decimals = whole
persons), linked from the Geostat "Population" page; the script finds the newest link on that page (the media id
changes with each release) and reads the newest year column.

Geography (as in transform_geostat_georgia_census2024.py):
  - first-level rows (Tbilisi, Adjara A.R., the nine regions) -> GEADM2019 P-codes (level region);
  - the self-governed units listed after each region -> the 63 units of GEMUN2019 (level municipality), matched by
    their English label ("C. Batumi Municipality" -> "Batumi"; MUNI_FIXES for the q/k spellings of this table);
  - rows "-" (occupied territories: Abkhazia, Akhalgori, Eredvi, Tighva, Kurta) and the empty "C. Ozurgeti*"-type
    rows (cities included in their municipality since 2017) are skipped; Abkhazia and the Tskhinvali region stay
    without a population;
  - every GEMUN2019 unit must appear once under its own region, the units of each region must add up exactly to the
    region and the regions to "Georgia" (checks only; the published figure is written). The national figure is also
    written for Georgia as a whole (GEADM2024, the "Countries" level).

Licence: Geostat terms of use — free reuse for any purpose, citing Geostat: the workbook is versioned.

Writes:
  data/raw/georgia/geostat_population/<file>.xlsx + SOURCE.md
  data/processed/population/georgia_geostat_population.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/download_geostat_georgia_population.py [--offline]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "georgia/geostat_population"
PAGE = "https://www.geostat.ge/en/modules/categories/41/population"
# "01-population-by-self-governed-unit.xlsx" (1 January); not "04-mid-year-population-by-self-governed-units"
LINK_RE = re.compile(r"media/\d+/(?:\d+-)?population-by-self-governed-unit[^\"' /]*\.xlsx", re.I)
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
RAW = schema.RAW_DIR / "georgia" / "geostat_population"
OUT = schema.PROCESSED_DIR / "population" / "georgia_geostat_population.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]
COUNTRY_LABEL = "Georgia"
HEADER_ROW = 4   # 1-based row with the years
REGIONS = {      # English first-level label of the workbook -> GEADM2019 P-code
    "C. Tbilisi Municipality": "GE11", "Abkhazia A.R.": "GE12", "Adjara A.R.": "GE15", "Guria": "GE23",
    "Imereti": "GE26", "Kakheti": "GE29", "Mtskheta-Mtianeti": "GE32", "Racha-Lechkhumi and Kvemo Svaneti": "GE35",
    "Samegrelo-Zemo Svaneti": "GE38", "Samtskhe-Javakheti": "GE41", "Kvemo Kartli": "GE44", "Shida Kartli": "GE47",
}
NO_UNITS = {"GE11"}   # Tbilisi: no self-governed units below it in the geometry
# spelling of this table -> COD-AB English name of GEMUN2019
MUNI_FIXES = {"Sighnagi": "Sighnaghi", "Tqibuli": "Tkibuli", "Tsqaltubo": "Tskaltubo",
              "Dedoplistsqaro": "Dedoplistskaro", "Tetritsqaro": "Tetritskaro"}

SOURCE_MD = """# Geostat — population as of 1 January {year} by regions and self-governed units

- **Publisher**: National Statistics Office of Georgia (Geostat).
- **Source page**: {page} ("Population" category, data file "Population as of 1 January by regions and self-governed units").
- **File URL**: {url}
- **Reference date**: 1 January {year}. Estimate based on the 2024 General Population Census plus natural and
  migration movement; no figures for the occupied territories (Abkhazia, Tskhinvali region / South Ossetia).
- **Download date**: {date}
- **Licence**: Geostat terms of use (https://www.geostat.ge/en/page/monacemta-gamoyenebis-pirobebi): free reuse for
  any purpose, citing "Source: National Statistics Office of Georgia (Geostat)".
- **Variable**: total population, published in thousands with three decimals (= whole persons). Shown as the
  region's total population in the tooltip and panel (Phase 0c F2, QUESTIONS.md Q58.3), never mixed with the shares
  of the map modes.
- **Geography**: Tbilisi, Adjara and the nine regions -> GEADM2019; self-governed units -> GEMUN2019. Checked: the
  units add up to their region and the regions to Georgia.
- **File**: `{file}` ({size} bytes, SHA-256 {sha}).
- **Reproduce**: `pipeline/download_geostat_georgia_population.py` → `data/processed/population/georgia_geostat_population.csv`.
"""


def muni_name(label: str) -> str:
    name = label.removeprefix("C. ").removesuffix(" Municipality").rstrip("*")
    return MUNI_FIXES.get(name, name)


def municipal_units() -> dict[str, tuple[str, str]]:
    """{COD-AB English name: (P-code, region P-code)} of GEMUN2019 (region = first four characters of the P-code)."""
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "GEMUN2019.regions.csv", dtype=str)
    return {n: (rid, rid[:4]) for rid, n in zip(cat["region_id"], cat["name_en"])}


def download() -> Path:
    page = requests.get(PAGE, headers=HEADERS, timeout=60)
    page.raise_for_status()
    links = sorted(set(LINK_RE.findall(page.text)), key=lambda s: int(s.split("/")[1]))
    if not links:
        raise SystemExit(f"no 'population by self-governed unit' workbook linked from {PAGE}")
    url = "https://www.geostat.ge/" + links[-1]
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise SystemExit(f"{url}: not an xlsx")
    RAW.mkdir(parents=True, exist_ok=True)
    for old in RAW.glob("*.xlsx"):
        old.unlink()
    path = RAW / url.rsplit("/", 1)[1]
    path.write_bytes(r.content)
    year = read(path)[0]
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, page=PAGE, url=url, date=dt.date.today().isoformat(), file=path.name,
        size=len(r.content), sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
    return path


def read(path: Path) -> tuple[int, list[tuple[str, object]]]:
    """(newest year, [(label, value of that year)]) of the data rows, in table order."""
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    header = rows[HEADER_ROW - 1]
    col = max(i for i, v in enumerate(header) if isinstance(v, int))
    out = [(str(r[0]).strip(), r[col]) for r in rows[HEADER_ROW:] if r[0] is not None and str(r[0]).strip()]
    return int(header[col]), out


def persons(v: float) -> int:
    n = round(v * 1000)
    if abs(v * 1000 - n) > 0.01:
        raise SystemExit(f"{v}: not a whole number of persons")
    return n


def parse(year: int, data: list[tuple[str, object]], units: dict[str, tuple[str, str]]) -> pd.DataFrame:
    total, region, rows = None, None, []
    region_pop: dict[str, int] = {}
    unit_sum: dict[str, int] = {}
    for label, v in data:
        if label.startswith(("-", "*")):         # footnotes
            continue
        if label == COUNTRY_LABEL:
            total = persons(v)
            continue
        if label in REGIONS:
            region = REGIONS[label]
            if isinstance(v, (int, float)):
                region_pop[region] = persons(v)
            continue
        if not isinstance(v, (int, float)):       # "-" occupied / None city included in its municipality
            continue
        name = muni_name(label)
        if region is None or name not in units:
            raise SystemExit(f"unknown self-governed unit {label!r}")
        code, parent = units[name]
        if parent != region:
            raise SystemExit(f"{label!r} listed under {region}, geometry says {parent}")
        if any(r["region_id"] == code for r in rows):
            raise SystemExit(f"{label!r} repeated")
        n = persons(v)
        rows.append({"region_id": code, "level": "municipality", "boundary_version": "GEMUN2019", "population": n})
        unit_sum[region] = unit_sum.get(region, 0) + n
    missing = {c for c, _ in units.values()} - {r["region_id"] for r in rows}
    if missing:
        raise SystemExit(f"units without a figure: {sorted(missing)}")
    for code, pop in region_pop.items():
        if code not in NO_UNITS and unit_sum.get(code) != pop:
            raise SystemExit(f"units of {code} add up to {unit_sum.get(code)}, region {pop}")
    if total is None or sum(region_pop.values()) != total:
        raise SystemExit(f"regions add up to {sum(region_pop.values())}, Georgia {total}")
    regions = [{"region_id": c, "level": "region", "boundary_version": "GEADM2019", "population": p}
               for c, p in region_pop.items()]
    # Georgia as a whole (GEADM2024, the enumerated territory drawn at the "Countries" level): the published figure,
    # which (like the regions) leaves out the occupied territories
    country = [{"region_id": "GE", "level": "NUTS0", "boundary_version": "GEADM2024", "population": total}]
    df = pd.DataFrame(regions + rows + country)
    df["year"] = year
    df["source_id"] = SOURCE_ID
    return df[POP_COLUMNS]


def main(argv: list[str]) -> int:
    if "--offline" in argv:
        files = sorted(RAW.glob("*.xlsx"))
        if not files:
            print(f"Missing workbook in {RAW}; run without --offline")
            return 1
        path = files[-1]
    else:
        path = download()
    year, data = read(path)
    df = parse(year, data, municipal_units())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(df)} units, 1 Jan {year}, "
          f"regions {int((df['level'] == 'region').sum())}, municipalities {int((df['level'] == 'municipality').sum())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
