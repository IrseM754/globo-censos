r"""Download Bulgaria's population on 31 December by district and municipality (National Statistical Institute, NSI)
and write the totals of Bulgaria, its NUTS 2 and NUTS 3 regions and its 265 municipalities (LAU 2024).

Phase 0c, F2 (QUESTIONS.md Q58.3): total population of each region from the newest official population statistic.
Eurostat demo_r_pjanaggr3 gives Bulgaria's NUTS regions on 1 January 2025 and the municipalities had none; the NSI
time series "Population by districts, municipalities, place of residence and sex" (one sheet per year, title "... AS
OF 31.12.YYYY") gives every district (oblast = NUTS 3) and municipality (obshtina = LAU) on 31 December.

Reading: on the newest sheet, the "Total" row is Bulgaria; each district row is followed by its municipalities, which
add up exactly to it (checked; that is how district rows are told apart from municipalities with the same name).
Municipalities are matched to GISCO LAU 2024 (BG_<district code><2 digits>) by English name (case, spaces around
hyphens ignored); a name found in two districts ("Byala") is resolved by the district, whose NUTS 3 code is the one
shared by its other municipalities in the GISCO LAU 2024 -> NUTS 2024 table. NUTS 2 = sum of its districts. Only
additions of published counts.

Licence: NSI "License to use statistical information" (free use citing the source, no derivative works): treated as
restrictive (CLAUDE.md), so the workbook is **not versioned** (regenerate with this script), only SOURCE.md.

Writes:
  data/raw/balgariya/nsi_population/Pop_6.1.1_Pop_DR_EN.xlsx (not versioned) + SOURCE.md
  data/processed/population/balgariya_nsi_population.csv   region_id, level, boundary_version, year, population,
                                                           source_id
Usage:
  .venv\Scripts\python.exe pipeline/download_nsi_population.py [--offline]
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

SOURCE_ID = "balgariya/nsi_population"
PAGE = "https://www.nsi.bg/en/content/2975/population-districts-municipalities-place-residence-and-sex"
URL = "https://www.nsi.bg/sites/default/files/files/data/timeseries/Pop_6.1.1_Pop_DR_EN.xlsx"
RAW = schema.RAW_DIR / "balgariya" / "nsi_population"
NAME = "Pop_6.1.1_Pop_DR_EN.xlsx"
OUT = schema.PROCESSED_DIR / "population" / "balgariya_nsi_population.csv"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]

SOURCE_MD = """# NSI Bulgaria — population by districts, municipalities, place of residence and sex (31 December {year})

- **Page**: {page}
- **File**: {url} (time series, one sheet per year 2010-{year}, sheet title "POPULATION BY DISTRICTS,
  MUNICIPALITIES, PLACE OF RESIDENCE AND SEX AS OF 31.12.{year}"); {size} bytes, SHA-256 {sha}.
- **Publisher**: National Statistical Institute of the Republic of Bulgaria (NSI), current population estimates.
- **Download date**: {today}
- **Licence**: NSI "License to use statistical information"
  (https://www.nsi.bg/en/pages/license-to-use-statistical-information-produced-and-disseminated-by-the-national-statistical-institute-485):
  free reproduction and use indicating the source (Source: National Statistical Institute), no derivative works.
  Treated as restrictive (CLAUDE.md): the workbook is **not versioned**; regenerate it with the script.
- **Reference date**: 31 December {year} (newest sheet); administrative division as of 31.12. of the year.
- **Use**: total population of Bulgaria, its districts (NUTS 3), NUTS 2 regions (sums of districts) and its 265
  municipalities (LAU 2024), shown as the region's population (Phase 0c F2), never mixed with the map shares.
- **Reproduce**: `pipeline/download_nsi_population.py` -> `data/processed/population/balgariya_nsi_population.csv`.
"""


def fetch() -> Path:
    r = requests.get(URL, headers=HEADERS, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise ValueError("not an xlsx workbook")
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / NAME).write_bytes(r.content)
    year = newest_sheet(RAW / NAME)[0]
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, page=PAGE, url=URL, size=len(r.content), sha=hashlib.sha256(r.content).hexdigest(),
        today=dt.date.today().isoformat()), encoding="utf-8")
    return RAW / NAME


def newest_sheet(path: Path) -> tuple[int, list[tuple]]:
    """(year, rows) of the newest year's sheet, the year read from the sheet title."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    best: tuple[int, list[tuple]] | None = None
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        title = next((str(c) for r in rows[:4] for c in r if c and "AS OF 31.12." in str(c)), "")
        m = re.search(r"AS OF 31\.12\.(\d{4})", title)
        if m and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), rows)
    wb.close()
    if best is None:
        raise ValueError("no sheet titled '... AS OF 31.12.YYYY'")
    return best


def districts(rows: list[tuple]) -> tuple[int, list[tuple[str, int, list[tuple[str, int]]]]]:
    """(Bulgaria's total, [(district, total, [(municipality, total), ...]), ...])."""
    data = [(str(r[0]).strip(), int(r[1])) for r in rows if r and r[0] and isinstance(r[1], (int, float))]
    (total,) = [v for n, v in data if n == "Total"]
    data = [d for d in data if d[0] != "Total"]
    out, i = [], 0
    while i < len(data):
        name, value = data[i]
        j, acc, munis = i + 1, 0, []
        while acc < value and j < len(data):
            munis.append(data[j])
            acc += data[j][1]
            j += 1
        if acc != value:
            raise ValueError(f"municipalities of {name} do not add up to it")
        out.append((name, value, munis))
        i = j
    if sum(v for _, v, _ in out) != total:
        raise ValueError("districts do not add up to Bulgaria")
    return total, out


def norm(name: str) -> str:
    return re.sub(r"\s*-\s*", "-", name.strip()).casefold()


def build(year: int, total: int, groups: list, lau: pd.DataFrame, lau_nuts: dict[str, str],
          nuts3_names: dict[str, str]) -> pd.DataFrame:
    """lau: GISCO LAU 2024 rows of Bulgaria (region_id, name, name_en); lau_nuts: LAU id -> NUTS 2024 NUTS 3."""
    by_name: dict[str, list[str]] = {}
    for r in lau.itertuples():
        by_name.setdefault(norm(r.name_en or r.name), []).append(r.region_id)
    rows = [("BG", "NUTS0", "NUTS2024", total)]
    matched: set[str] = set()
    for district, value, munis in groups:
        unique = [by_name[norm(m)][0] for m, _ in munis if len(by_name.get(norm(m), [])) == 1]
        codes = {lau_nuts[u] for u in unique}
        if len(codes) != 1:
            raise ValueError(f"{district}: municipalities in NUTS 3 regions {codes}")
        (nuts3,) = codes
        want = "Sofia City Province" if district == "Sofia (stolitsa)" else f"{district} Province"
        if nuts3_names[nuts3] != want:
            raise ValueError(f"{district}: NUTS 3 {nuts3} is {nuts3_names[nuts3]}")
        rows.append((nuts3, "NUTS3", "NUTS2024", value))
        for m, v in munis:
            ids = [i for i in by_name.get(norm(m), []) if lau_nuts[i] == nuts3]
            if len(ids) != 1:
                raise ValueError(f"{district} / {m}: no single LAU 2024 municipality ({ids})")
            rows.append((ids[0], "LAU", "LAU2024", v))
            matched.add(ids[0])
    if matched != set(lau["region_id"]):
        raise ValueError(f"LAU 2024 municipalities without a figure: {sorted(set(lau['region_id']) - matched)}")
    df = pd.DataFrame(rows, columns=["region_id", "level", "boundary_version", "population"])
    n3 = df[df["level"] == "NUTS3"]
    n2 = n3.groupby(n3["region_id"].str[:4])["population"].sum()
    df = pd.concat([df, pd.DataFrame({"region_id": n2.index, "level": "NUTS2", "boundary_version": "NUTS2024",
                                      "population": n2.values})], ignore_index=True)
    df["year"], df["source_id"] = year, SOURCE_ID
    return df[POP_COLUMNS]


def main(argv: list[str]) -> int:
    path = RAW / NAME if "--offline" in argv else fetch()
    year, rows = newest_sheet(path)
    total, groups = districts(rows)
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau = cat[cat["region_id"].str.startswith("BG_")]
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau_nuts = dict(zip(corr["lau_id"], corr["nuts3"]))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts3_names = dict(zip(nuts["region_id"], nuts["name_en"]))
    out = build(year, total, groups, lau, lau_nuts, nuts3_names)
    want2 = set(nuts.loc[(nuts["level"] == "NUTS2") & nuts["region_id"].str.startswith("BG"), "region_id"])
    if set(out.loc[out["level"] == "NUTS2", "region_id"]) != want2:
        raise ValueError("NUTS 2 regions differ from the catalogue")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(OUT, out.groupby("level").size().to_dict(), "year", year, "Bulgaria", total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
